"""Display pinned explanations beside the exact TAM relation and verified outcomes."""
import json
import sys
from zipfile import ZipFile

from scripts.rq3_stage_audit import TARGETS, require, validate
from scripts.verify_gemini import PINS, bind


def inspect(package, case):
    pin = PINS[case]
    prefix = case + "-" + pin["patch"]

    def read(suffix):
        name, = [n for n in package.namelist() if n.endswith("/" + suffix)]
        return json.loads(package.read(name))

    response = read(pin["key"] + ".response.json")
    bind(case, response)
    content = response["candidates"][0]["content"]["parts"][0]["text"]
    explanation = json.loads(content)["explanation"]
    require(isinstance(explanation, str) and explanation.strip(), "Missing explanation")
    verification = read(prefix + "/verification.json")
    validate({"case": case, "verification": verification}, pin["patch"])
    relations = read(prefix + "/tam.json")["relations"]
    target, direction, count = TARGETS[case]
    require(len(relations) == count and {r["id"] for r in relations} ==
            set(verification["stages"]["baseline"]["labels"]), "TAM scope")
    relation, = [r for r in relations if r["id"] == target]
    expected = "deny" if direction == "over-permission" else "allow"
    require(target == pin["target"] and relation["expected"] == expected, "Expectation")
    print(case, relation, direction, "-> match")
    print(explanation)
    print("Allowed at target:", [(r["source"], r["port"]) for r in relations
          if r["destination"] == relation["destination"] and r["expected"] == "allow"])


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        for name in TARGETS:
            inspect(archive, name)
