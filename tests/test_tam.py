from contextlib import redirect_stdout
from copy import deepcopy
from importlib.resources import files
import io
import json
from pathlib import Path
import tempfile
import unittest

from jsonschema import Draft202012Validator

from netpolguard.cli import main
from netpolguard.tam import TamInputError, load_tam, validate_tam


ROOT = Path(__file__).resolve().parents[1]


class TamValidationTests(unittest.TestCase):
    def setUp(self):
        self.document = load_tam(ROOT / "examples/tam/minimal.yaml")

    def codes(self, document=None):
        return {i.code for i in validate_tam(self.document if document is None else document)}

    def test_schema_is_valid_and_example_does_not_mutate(self):
        schema = json.loads(files("netpolguard.tam").joinpath("tam-v1alpha1.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        before = deepcopy(self.document)
        self.assertEqual(validate_tam(self.document), [])
        self.assertEqual(before, self.document)

    def test_invalid_structure(self):
        for field, value in [("port", 0), ("port", 65536), ("port", True), ("port", "80"),
                             ("protocol", "ICMP"), ("protocol", "tcp"), ("expected", "permit")]:
            with self.subTest(field=field, value=value):
                doc = deepcopy(self.document)
                doc["relations"][0][field] = value
                self.assertTrue(validate_tam(doc))

    def test_schema_rejects_unknown_missing_empty_and_version(self):
        variants = [None, [], {}, {**self.document, "apiVersion": "netpolguard/v2"},
                    {**self.document, "typo": 1}, {**self.document, "relations": []}]
        missing = deepcopy(self.document)
        del missing["workloads"][0]["namespace"]
        variants.append(missing)
        empty_labels = deepcopy(self.document)
        empty_labels["workloads"][0]["matchLabels"] = {}
        variants.append(empty_labels)
        for doc in variants:
            with self.subTest(document=doc):
                self.assertTrue(validate_tam(doc))

    def test_dangling_source_and_destination(self):
        self.document["relations"][0].update(source="missing", destination="also-missing")
        issues = validate_tam(self.document)
        self.assertEqual({i.path for i in issues}, {"/relations/0/source", "/relations/0/destination"})
        self.assertEqual(self.codes(), {"reference.dangling"})

    def test_duplicate_ids_and_workload_aliases(self):
        self.document["workloads"].append(deepcopy(self.document["workloads"][0]))
        self.assertIn("workload.duplicate_id", self.codes())
        self.assertIn("workload.duplicate_identity", self.codes())
        self.document["workloads"][-1]["id"] = "alias"
        self.assertNotIn("workload.duplicate_id", self.codes())
        self.assertIn("workload.duplicate_identity", self.codes())
        self.document["relations"][1]["id"] = self.document["relations"][0]["id"]
        self.assertIn("relation.duplicate_id", self.codes())

    def test_duplicate_and_conflicting_edges(self):
        copy = deepcopy(self.document["relations"][0])
        copy["id"] = "another-id"
        self.document["relations"].append(copy)
        self.assertIn("relation.duplicate", self.codes())
        copy["expected"] = "deny"
        self.assertIn("relation.conflict", self.codes())

    def test_direction_port_protocol_and_namespace_are_distinct(self):
        original = self.document["relations"][0]
        for identifier, changes in [("reverse", {"source": "database", "destination": "frontend"}),
                                    ("udp", {"protocol": "UDP"}), ("other-port", {"port": 5433})]:
            self.document["relations"].append({**original, "id": identifier, **changes})
        another = {**self.document["workloads"][0], "id": "other", "namespace": "other"}
        self.document["workloads"].append(another)
        self.document["relations"].append({**original, "id": "other-ns", "source": "other"})
        self.assertEqual(validate_tam(self.document), [])

    def test_label_keys_values_and_escaped_error_paths(self):
        for key in ["app.kubernetes.io/name", "app", "team/role"]:
            self.document["workloads"][0]["matchLabels"] = {key: ""}
            self.assertEqual(validate_tam(self.document), [])
        for key in ["/name", "Upper.io/name", "a//b", "bad key", "x" * 64, "a..b/name"]:
            self.document["workloads"][0]["matchLabels"] = {key: "frontend"}
            self.assertIn("label.invalid_key", self.codes())
        issues = validate_tam(self.document)
        self.assertIn("a..b~1name", issues[0].path)
        self.document["workloads"][0]["matchLabels"] = {"app": True}
        self.assertIn("schema.type", self.codes())

    def test_errors_are_deterministic(self):
        self.document["relations"][0].update(source="missing", port=-1, protocol="X")
        self.assertEqual(validate_tam(self.document), validate_tam(self.document))
        self.assertEqual(validate_tam(self.document), sorted(validate_tam(self.document)))

    def test_identifier_and_label_must_not_end_in_newline(self):
        for field in ["id", "name", "namespace"]:
            doc = deepcopy(self.document)
            doc["workloads"][0][field] += "\n"
            self.assertTrue(validate_tam(doc), field)
        self.document["workloads"][0]["matchLabels"]["app"] = "frontend\n"
        self.assertTrue(validate_tam(self.document))

    def test_json_compatible_api_input_only(self):
        self.assertIn("input.value", self.codes({1: "invalid-key"}))
        self.assertIn("input.value", self.codes(float("nan")))
        circular = []
        circular.append(circular)
        self.assertIn("input.value", self.codes(circular))


class LoadingAndCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def write(self, text, suffix=".yaml"):
        path = Path(self.temp.name) / ("tam" + suffix)
        path.write_text(text, encoding="utf-8")
        return path

    def test_ambiguous_or_unsafe_yaml_is_rejected(self):
        for text in ["a: 1\na: 2", "a: {b: 1, b: 2}", "a: &x []\nb: *x",
                     "a: 1\n---\nb: 2", "!!python/object:os.system {}", "a: 2026-09-28", "1: a"]:
            with self.subTest(text=text), self.assertRaises(TamInputError):
                load_tam(self.write(text))

    def test_duplicate_json_and_nonfinite_numbers_are_rejected(self):
        for text in ['{"a": 1, "a": 2}', '{"a": NaN}', '{"a": Infinity}', '{']:
            with self.subTest(text=text), self.assertRaises(TamInputError):
                load_tam(self.write(text, ".json"))

    def test_extremely_long_integer_reports_input_error(self):
        with self.assertRaises(TamInputError):
            load_tam(self.write('{"port": ' + '1' * 5000 + '}', '.json'))

    def test_size_encoding_extension_missing_file(self):
        with self.assertRaises(TamInputError):
            load_tam(self.write(" " * (1024 * 1024 + 1)))
        with self.assertRaises(TamInputError):
            load_tam(self.write("{}", ".txt"))
        with self.assertRaises(TamInputError):
            load_tam(Path(self.temp.name) / "missing.json")
        path = self.write("{}")
        path.write_bytes(b"\xff")
        with self.assertRaises(TamInputError):
            load_tam(path)

    def test_cli_success_invalid_and_read_error(self):
        cases = [(ROOT / "examples/tam/minimal.yaml", 0), (self.write("{}"), 2),
                 (Path(self.temp.name) / "missing.json", 2)]
        for path, expected in cases:
            with self.subTest(path=path):
                out = io.StringIO()
                with redirect_stdout(out):
                    code = main(["validate-tam", str(path)])
                report = json.loads(out.getvalue())
                self.assertEqual(code, expected)
                self.assertEqual(report["valid"], expected == 0)
                self.assertEqual(report["validationScope"], "offline-structure-and-references")

    def test_json_and_yaml_same_contract(self):
        doc = load_tam(ROOT / "examples/tam/minimal.yaml")
        loaded = load_tam(self.write(json.dumps(doc), ".json"))
        self.assertEqual(doc, loaded)
        self.assertEqual(validate_tam(loaded), [])


if __name__ == "__main__":
    unittest.main()
