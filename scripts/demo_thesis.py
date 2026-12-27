"""Offline thesis demonstration. Read archived observations, never contact a cluster."""
import argparse
import csv
from pathlib import Path
from statistics import median

from netpolguard.diff import compare
from netpolguard.probe_planner import build_plan
from netpolguard.remediation.core import digest, propose_rule, validate_proposal
from scripts.rq2_synthetic import scenarios
from scripts.score_single_node import read, check

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/experiments"
CASES = ("blocked", "open")
LABELS = {"under-permission": "THIẾU QUYỀN", "over-permission": "THỪA QUYỀN", "match": "khớp"}


def measured(folder, case, method):
    rows = read(DOCS / "rq3-history.json")["runs"]
    row = next(x for x in rows if (x["case"], x["method"]) == (case, method))
    tam = read(folder / "tam.json")
    q = read(folder / "proposal.json")
    old, new = validate_proposal(q, tam)
    check(q["method"] == method and all(q[k] == v for k, v in row["bindings"].items()), case)
    check({q["targetRelationId"]: q["targetClassification"]} == row["target"], case)
    result = {}
    for stage in ("before", "after"):
        oam = read(folder / stage / "oam.json")
        check(digest(oam) == row["observations"][stage]["oamSha256"], (case, stage, "OAM"))
        report = compare(tam, oam)
        check(report["exitCode"] == int(stage == "before"), stage)
        check(report["summary"]["fullyObservedRelations"] == len(tam["relations"]), stage)
        actual = {r["relationId"]: r["classification"] for r in report["relations"]
                  if r["classification"] != "match"}
        check(actual == (row["target"] if stage == "before" else {}), stage)
        result[stage] = report
    check(row["apiAccepted"] and row["fixed"] and not row["newDrift"], case)
    return tam, old, new, result


def grants(policy):
    spec = policy["spec"]
    check(spec["podSelector"] == {"matchLabels": {"app": "api"}} and
          spec["policyTypes"] == ["Ingress"], "Unexpected destination")
    groups = []
    for rule in spec["ingress"]:
        check(set(rule) == {"from", "ports"} and rule["ports"] == [{"port": 8080, "protocol": "TCP"}],
              "Unexpected rule")
        names = []
        for peer in rule["from"]:
            name = peer["podSelector"]["matchLabels"]["app"]
            check(peer == {"podSelector": {"matchLabels": {"app": name}}}, "Unexpected selector")
            names.append(name)
        groups.append("[" + ", ".join(names) + "]")
    return " + ".join(groups) + " -> api:8080/TCP"


def example(data, case, pause=False):
    root = data / "rule" / (case + "-verified")
    tam, old, new, result = measured(root, case, "rule-based")
    mt, mo, candidate, saved = measured(data / "model" / (case + "-verified"), case, "model-import")
    check(tam == mt and old == mo, case)
    before = result["before"]
    print(f"\n1. {case} | So sánh TAM với kết nối TCP đã ghi trên Kubernetes")
    for r in before["relations"]:
        seen = {p["observed"] for p in r["probes"]}
        check(len(seen) == 1, r["relationId"])
        print(f"  {r['source']:9} -> {r['destination']}:{r['port']}  "
              f"mong đợi {r['expected']:5} | quan sát {seen.pop():5} | {LABELS[r['classification']]}")
    s = before["summary"]
    print(f"  {s['totalRelations']} quan hệ, {s['plannedProbes']} cặp Pod, "
          f"{s['attemptCount']} lần thử. Mã so sánh trước sửa = {before['exitCode']}")
    if pause:
        input("Enter để xem bản vá... ")
    target = next(r for r in before["relations"] if r["classification"] != "match")
    rule = propose_rule(tam, read(root / "before/oam.json"), old, target["relationId"])
    check(rule["after"] == new, "Rule does not reproduce the measured policy")
    print("\n2. Đề xuất theo quy tắc vừa tạo trùng với chính sách đã xác minh")
    for name, policy in (("Lỗi", old), ("Quy tắc", new), ("Qwen3 4B đã lưu", candidate)):
        print(f"  {name:17} {grants(policy)}")
    if pause:
        input("Enter để xem kết quả sau sửa... ")
    print("\n3. Tính lại từ hai lượt đo sau sửa riêng biệt")
    for label, report in (("Quy tắc", result["after"]), ("Qwen3 4B", saved["after"])):
        print(f"  {label}: {report['summary']['match']}/{len(tam['relations'])} khớp, "
              f"mã so sánh = {report['exitCode']}")
    print("  Hai ca phát triển. Cần người duyệt bản vá. Không tự áp dụng.")


def selection():
    case, tam, old, new = next(scenarios(False))
    check(case == "remove", case)
    print("\n4. Ví dụ giả lập riêng | Xóa chính sách chiều vào của alpha")
    for name, rule in (("S1", "namespace-endpoints-v1"), ("S2", "relation-endpoints-v1")):
        plan = build_plan(tam, "change-aware", old, new, tam, selection_rule=rule)
        print(f"  {name}: chọn {len(plan['selectedRelations'])}/{len(tam['relations'])}, "
              f"chưa thử {len(plan['omittedRelationIds'])} quan hệ ngoài kế hoạch")
        if name == "S2":
            print(" ", ", ".join(r["relationId"] for r in plan["selectedRelations"]))
    print("  Đây chỉ là kế hoạch. Không có kết quả kết nối từ ví dụ này.")


def demo_pair():
    with (DOCS / "ec2-180/pairs.csv").open(encoding="utf8") as f:
        row, = [r for r in csv.DictReader(f) if r["profile"] == "small" and r["round"] == "1"
                and r["application"] == "teastore" and r["case"] == "missing-rule"]
    return row


def ec2_case(path):
    data, row = read(path), demo_pair()
    check(digest(data) == "5f34b236f317d3cbfadcba1ab9e74fc7b75c3e329222ccebaea15ad7fb3c8c93",
          "EC2 replay data changed")
    replay = data["replay"]
    check(all(replay[k] == row[k] for k in ("profile", "round", "application", "case", "block"))
          and replay["archive"] == f"case{int(row['index']):02}" and replay["runtimeS2"] is False,
          "Wrong replay")
    reports = {}
    for app in ("teastore", "online-boutique"):
        raw = data["apps"][app]
        result = compare(raw["tam"], raw["oam"])
        check(not result["issues"] and raw["oam"]["strategy"] == "full-matrix"
              and result["summary"]["coverage"] == 1, app)
        reports[app] = result
    drift = {a + "/" + r["relationId"]: r["classification"] for a, report in reports.items()
             for r in report["relations"] if r["classification"] != "match"}
    check(drift == {"teastore/r010": "under-permission"}
          and replay["selected"] == "teastore/r010 teastore/r015", "Different relations")
    selected = set(replay["selected"].split())
    probes = [a + "/" + p["relationId"] for a, d in data["apps"].items() for p in d["oam"]["plan"]]
    check(len(probes) == int(row["full_attempts"]) == replay["fullAttempts"]
          and sum(k in selected for k in probes) == replay["projectedAttempts"], "Probe count")
    print("\nRQ2 | TeaStore, quy mô nhỏ, vòng 1, ca xóa quy tắc cho phép vào teastore-auth")
    for app, report in reports.items():
        stats = report["summary"]
        print(f"  {app}: {stats['match']}/{stats['totalRelations']} quan hệ khớp theo OAM toàn ma trận")
        for r in report["relations"]:
            if app + "/" + r["relationId"] in selected:
                expected = "cho phép" if r["expected"] == "allow" else "từ chối"
                print(f"    {r['relationId']} {r['source']} -> {r['destination']}:{r['port']}/{r['protocol']}"
                      f" | kỳ vọng {expected} | {LABELS[r['classification']]}")
    print(f"  Đã đo: toàn ma trận {len(probes)} lần ({float(row['full_seconds']):.2f} giây), "
          f"S1 {row['change_attempts']} lần ({float(row['change_seconds']):.2f} giây).")
    print(f"  Phát lại kế hoạch S2 trên dữ liệu S1, dự kiến {replay['projectedAttempts']} lần cho hai quan hệ trên.")
    print("  Số lần chỉ tính kết nối chính. Đây là một cặp minh họa, nhãn sơ bộ.")


def totals():
    print("\n5. RQ2 | 180 cặp EC2 đo toàn ma trận và S1")
    with (DOCS / "ec2-180/pairs.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    check(len(rows) == len({(r["profile"], r["round"], r["application"], r["case"]) for r in rows}) == 180,
          "Pair count")
    for profile, label in (("small", "Nhỏ"), ("medium", "Vừa")):
        group = [r for r in rows if r["profile"] == profile]
        check(len(group) == 90, profile)
        full, reduced = [sum(int(r[m + "_attempts"]) for r in group) for m in ("full", "change")]
        pct = median(100 * (1 - float(r["change_seconds"]) / float(r["full_seconds"])) for r in group)
        print(f"  {label}: {len(group)} cặp, {full} -> {reduced} lần thử chính, "
              f"trung vị giảm thời gian theo cặp {pct:.2f}%")
    print("  S1 bỏ qua ứng dụng ở không gian tên khác.")


def check_coverage(rows, saved, labels):
    import json
    targets = saved["selectedByCase"]
    scope = {rid for ids in targets.values() for rid in ids}
    check({r["case"] for r in rows} == targets.keys() == labels.keys(), "S2 coverage cases")
    check(len(scope) == 4 and scope == saved["relations"].keys(), "S2 distinct relations")
    skipped = matches = hits = 0
    for row in rows:
        key = row["case"]
        picked = set(targets[key])
        observed = json.loads(row["selectedDrift"])
        counts = labels[key]["selected"]
        check(len(picked) == 2 and observed.keys() <= picked and
              len(picked) + int(row["untestedCount"]) == 48 and
              int(row["untestedCount"]) == counts["untested"], "S2 coverage count")
        check(not any(counts[k] for k in ("wrongDirection", "fp", "fn"))
              and counts["tp"] == len(observed) and counts["tn"] == len(picked) - len(observed)
              and not labels[key]["missedByBoth"], "S2 preliminary counts")
        skipped += counts["untested"]
        matches += counts["tn"]
        hits += counts["tp"]
    check((skipped, matches, hits) == (828, 20, 16), "S2 coverage totals")
    return skipped, matches, hits


def s2_totals():
    import json
    from math import isclose

    print("\nRQ2 | S2, quy mô nhỏ, 5/5 vòng theo lịch thử. Nhãn sơ bộ. Tách riêng 180 cặp S1.")
    coverage = read(DOCS / "s2-coverage.json")
    labels = read(DOCS / "s2-labels.json")
    check(labels["mainEvaluationEligible"] is False, "Expected preliminary labels")
    static = read(DOCS / "npguard-comparison.json")
    predictions = {r["case"]: r["static"] for r in static}
    check(len(predictions) == len(static) == 18, "NP-Guard cases")
    agreements = []
    previous = {}
    for n in range(1, 6):
        path = DOCS / ("s2-small-r1/pairs.csv" if n == 1 else
                       f"s2-small-r23/pairs-r{n}.csv" if n <= 3 else f"s2-small-r45/pairs-r{n}.csv")
        if n > 3:
            extra = read(DOCS / f"s2-small-r45/summary-r{n}.json")
            check(extra["round"] == n and extra["mainEvaluationEligible"] is False
                  and extra["coverage"] == coverage["rounds"]["1"], "S2 follow-up scope")
            labels["rounds"][str(n)] = extra["comparisons"]
        with path.open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        first = {r["case"]: r["first"] for r in rows}
        check([int(r["index"]) for r in rows] == list(range(18)) and len(first) == 18
              and list(first.values()).count("full-matrix") == 9
              and list(first.values()).count("change-aware") == 9, "S2 schedule")
        if previous:
            check(previous.keys() == first.keys() and all(first[k] != previous[k] for k in first),
                  "S2 cases or order changed")
        else:
            example_rows = rows
        previous = first
        check(first.keys() == predictions.keys(), "NP-Guard case mismatch")
        agreements.append(sum(
            predictions[r["case"]] == {key: value for key, value in json.loads(r["referenceDrift"]).items()
                                       if key != "teastore/r008"} for r in rows))
        reductions = {}
        controls = 0
        for r in rows:
            ref = json.loads(r["referenceDrift"])
            controls += not ref
            check(ref == json.loads(r["selectedDrift"]) and int(r["untestedCount"]) == 46,
                  "S2 drift")
            reduction = 100 * (1 - float(r["s2Seconds"]) / float(r["fullSeconds"]))
            check(isclose(reduction, float(r["reductionPct"]), abs_tol=1e-9), "S2 timing")
            reductions[r["case"]] = reduction
        full, chosen = [sum(int(r[k]) for r in rows) for k in ("fullAttempts", "s2Attempts")]
        print(f"  Vòng {n}: {len(rows)} cặp, {full} -> {chosen} lần thử chính, "
              f"trung vị giảm thời gian {median(reductions.values()):.2f}%")
        for app in ("teastore", "online-boutique"):
            group = [v for k, v in reductions.items() if k.startswith(app + "/")]
            check(len(group) == 9, "S2 application")
            windows = [100 * (1 - float(r["s2TargetWindow"]) / float(r["fullTargetWindow"]))
                       for r in rows if r["case"].startswith(app + "/")]
            print(f"    {app}: toàn nhánh {median(group):.2f}%, thăm dò ứng dụng bị sửa {median(windows):.2f}%")
        check(controls == 2, "S2 controls")
        skipped, matches, hits = check_coverage(rows, coverage, labels["rounds"][str(n)])
    print("  Mỗi vòng: 16 ca có cùng sai lệch với toàn ma trận, 2 ca đối chứng.")
    print("  90 cặp từ 18 ca lặp lại. Vòng 3 chỉ tính lượt đo lại hoàn chỉnh của ca bị ngắt.")
    print(f"  Mỗi vòng có 18 × 48 = 864 lượt quan hệ. S2 đo {hits + matches} lượt"
          f" ({hits} sai lệch, {matches} khớp), còn {skipped} lượt chưa thử.")
    print("  NP-Guard so với toàn ma trận trên 47/48 quan hệ. Loại kết nối nội bộ TeaStore r008.")
    print("  Số ca trùng tập và chiều sai lệch theo vòng:", ", ".join(f"{x}/18" for x in agreements))
    print("  Cùng 18 ca lặp lại. Đối chiếu tĩnh không thay thế rà soát nhãn độc lập.")
    print("  Qua năm vòng, S2 chỉ chọn 4/48 quan hệ khác nhau trên hai dịch vụ đích.")
    print("  Một quan hệ có thể cần nhiều lần kết nối giữa các bản sao Pod.")
    medium_totals()
    return example_rows


def medium_totals():
    from collections import Counter
    from math import isclose

    with (DOCS / "s2-medium-stages.csv").open(encoding="utf8") as stream:
        stages = list(csv.DictReader(stream))
    check(digest(stages) == "415c4e01016e8d2cf7e67121351860311061fdf6938131dfedb23c332a450600",
          "Medium stage evidence changed")
    by_case = {r["case"]: r for r in stages}
    first = read(DOCS / "s2-medium-fragments.json")["fragments"]
    batches = [read(DOCS / f"s2-medium-{tag}.json")["pairs"] for tag in ("06-09", "10-13", "14-17")]
    expected = read(DOCS / "s2-direction-counts.json")["medium"]
    cases, directions = set(), Counter()
    print("\nS2 quy mô vừa | Phát lại số liệu đã lưu, tách riêng bốn đợt")
    for i, rows in enumerate((first, *batches), 1):
        full = selected = 0
        reductions = []
        for row in rows:
            key = row.get("case") or row["key"]
            check(key not in cases and row["referenceDrift"] == row["selectedDrift"], "Medium case mismatch")
            cases.add(key)
            directions.update(row["referenceDrift"].values())
            wall = row["strategyWallSeconds"]
            stage = by_case[key]
            check(int(stage["block"]) == i and int(stage["referenceDrifts"]) == len(row["referenceDrift"])
                  and float(stage["full_branchSeconds"]) == wall["full-matrix"]
                  and float(stage["s2_branchSeconds"]) == wall["change-aware"]
                  and int(stage["s2_targetSamples"]) == row["attempts"]["change-aware"],
                  "Medium stage mismatch")
            reduction = 100 * (1 - wall["change-aware"] / wall["full-matrix"])
            check(isclose(reduction, row["timeReductionPct"], abs_tol=1e-8), "Medium timing")
            reductions.append(reduction)
            full += row["attempts"]["full-matrix"]
            selected += row["attempts"]["change-aware"]
        print(f"  Đợt {i} gồm {len(rows)} cặp, {full} → {selected} lần thử chính."
              f" Trung vị giảm thời gian {median(reductions):.2f}%".replace(".", ","))
    check(len(cases) == expected["slots"] == expected["distinctCases"]
          and directions == expected["sameDirectionHits"] and expected["controlSlots"] == 2 and not any(expected["controlAlerts"].values()),
          "Medium counts changed")
    print(f"  Cùng phát hiện {directions['under-permission']} lượt thiếu quyền và"
          f" {directions['over-permission']} lượt thừa quyền. Cả hai ca đối chứng đều không phát cảnh báo.")

    case = by_case["teastore/missing-rule"]

    def seconds(key):
        return f"{float(case[key + 'Seconds']):.1f}".replace(".", ",")

    print("  TeaStore | Xóa quy tắc, quy mô vừa, vòng 1. Chỉ một lượt đo.")
    print(f"  Toàn nhánh: {seconds('full_branch')} → {seconds('s2_branch')} giây.")
    print(f"  Trong nhánh S2, thăm dò TeaStore mất {seconds('s2_window')} giây.")
    print(f"  {case['s2_targetSamples']} lần thử chính mất {seconds('s2_primary')} giây, "
          f"kiểm tra trước và sau mất {seconds('s2_controls')} giây.")
    print("  Đây là các khoảng nằm trong thời gian thăm dò. Phần còn lại chưa tách chi tiết.")
    print("  Xem docs/experiments/s2-medium-stages.csv, dòng teastore/missing-rule.")


def s2_case(path):
    rows = s2_totals()
    data = read(path)
    check(data["rows"] == rows and rows[0]["case"] == "teastore/missing-rule", "S2 inputs")
    for strategy, prefix, skipped in (("full-matrix", "full", 0), ("change-aware", "s2", 46)):
        observed = {}
        attempts = 0
        for app in ("teastore", "online-boutique"):
            raw = data[strategy][app]
            result = compare(raw["tam"], raw["oam"])
            check(not result["issues"] and raw["oam"]["strategy"] == strategy, app)
            attempts += result["summary"]["attemptCount"]
            observed.update({app + "/" + r["relationId"]: r["classification"] for r in result["relations"]})
        check(len(observed) == 48 and observed["teastore/r010"] == "under-permission"
              and observed["teastore/r015"] == "match" and list(observed.values()).count("match") == 47-skipped
              and list(observed.values()).count("untested") == skipped
              and attempts == int(rows[0][prefix + "Attempts"]), "S2 case00")
        seconds = float(rows[0][prefix + "Seconds"])
        print(f"  Vòng 1, xóa quy tắc TeaStore | {strategy}: {attempts} lần thử, {seconds:.2f} giây")
    print("  r010 thiếu quyền, r015 khớp. S2 chưa kiểm tra 19 quan hệ TeaStore và 27 Online Boutique.")


def rollback_case(folder, app):
    row = next(r for r in read(DOCS / "rq3-history.json")["runs"]
               if r["case"] == app and r["method"] == "rule-based")
    tam, proposal = read(folder / "tam.json"), read(folder / "proposal.json")
    validate_proposal(proposal, tam)
    check(row["rollbackProbed"] and proposal["method"] == row["method"]
          and all(proposal[k] == v for k, v in row["bindings"].items()), app)
    target = proposal["targetRelationId"]
    check(row["target"] == {target: proposal["targetClassification"]}, target)
    runs = set()
    print(f"\n{app} | Bản vá theo quy tắc | {len(tam['relations'])} quan hệ")
    for stage, title in (("before", "Trước sửa"), ("after", "Sau sửa"), ("restored", "Khôi phục cấu hình lỗi")):
        oam = read(folder / stage / "oam.json")
        saved = row["observations"][stage]
        check(digest(oam) == saved["oamSha256"] and oam["strategy"] == "full-matrix", stage)
        report = compare(tam, oam)
        expected = {} if stage == "after" else row["target"]
        check(report["exitCode"] == int(bool(expected)) and report["runId"] not in runs
              and report["summary"]["fullyObservedRelations"] == row["relations"], stage)
        runs.add(report["runId"])
        drift = {r["relationId"]: r["classification"] for r in report["relations"]
                 if r["classification"] != "match"}
        check(drift == expected == saved["drift"], stage)
        r = next(x for x in report["relations"] if x["relationId"] == target)
        if stage == "before":
            intent = "cho phép" if r["expected"] == "allow" else "từ chối"
            print(f"  {target} | {r['source']} -> {r['destination']} {r['port']}/{r['protocol']} | cần {intent}")
        print(f"  {title} | {LABELS[r['classification']]} | {report['summary']['match']} khớp"
              f" | {len(oam['attempts'])} lần thử")


def protocol_example(folder):
    tam, oam, policy = (read(folder / f"{key}.json") for key in ("tam", "oam", "policy"))
    case = "teastore/protocol-mismatch"
    row, = [x for x in read(DOCS / "rq3-rule-replay.json")["cases"] if x["case"] == case]
    check(digest(oam) == row["oamSha256"] and row["observed"] == {"teastore/r010": "under-permission"},
          "Unexpected measured input")
    proposal = propose_rule(tam, oam, policy, "r010")
    _, after = validate_proposal(proposal, tam)
    check(digest(after) == row["afterSha256"] and row["staticAfter"] == {}, "Changed candidate")
    relation, = [r for r in tam["relations"] if r["id"] == "r010"]
    src, dst = relation["source"], relation["destination"]
    check((src, dst, relation["protocol"], relation["port"]) ==
          ("teastore-webui", "teastore-auth", "TCP", 8080), "Changed TAM")
    records = read(folder / "connections.json")
    values = []
    for stage in ("baseline", "before", "after"):
        record = records[stage]
        check(record["src"] == f"kltn-s4-teastore/{src}[Deployment]" and
              record["dst"] == f"kltn-s4-teastore/{dst}[Deployment]", "Wrong workload pair")
        values.append(record["conn"])
    check(values == ["TCP 8080", "UDP 8080", "TCP 8080,UDP 8080"], "Changed static result")
    print(f"\nCA RIÊNG | TeaStore r010 | {src} -> {dst}")
    print("  TAM yêu cầu TCP 8080. OAM trước sửa ghi nhận THIẾU QUYỀN.")
    print("  Đã tạo lại bản vá theo quy tắc. Dự đoán của NP-Guard cho cặp này")
    for label, value in zip(("Nền", "Trước sửa", "Sau sửa"), values):
        print(f"    {label:10} | {value}")
    print("  TCP được khôi phục theo dự đoán. UDP đã có trước khi vá và nằm ngoài TAM.")
    print("  Cần rà soát quyền UDP. Chưa kiểm chứng bản vá này trên cụm.")


def final_results():
    from scripts.recalculate_thesis import calculate
    result = calculate(DOCS)
    r = result["RQ1"]
    print("\nRQ1 | Đối chiếu toàn ma trận với nhãn tham chiếu trên EC2")
    print(f"  {r['pairs']} cặp từ 18 ca lặp ở hai quy mô. "
          f"{r['over']} lượt thừa quyền, {r['under']} lượt thiếu quyền.")
    print(f"  Báo sai {r['fp']}, bỏ sót {r['fn']}, sai chiều {r['wrongDirection']}. "
          "Các lượt lặp không phải lỗi độc lập.")
    print(f"  Precision {r['precision']:.3f}, Recall {r['recall']:.3f}, F1 {r['f1']:.3f}, "
          f"tỷ lệ dương tính giả {r['falsePositiveRate']:.2%} trên {r['tn']+r['fp']} lượt âm.")
    print("\nRQ2 | S2 trên EC2, đo riêng với S1")
    for key, label in (("small", "Nhỏ"), ("medium", "Vừa")):
        row = result["S2"][key]
        print(f"  {label}: 90 cặp, {row['fullAttempts']} -> {row['s2Attempts']} lần thử chính, "
              f"giảm {row['attemptReductionPct']:.2f}%, "
              f"phát hiện đúng chiều {row['hits']}/{row['referenceAlerts']} lượt sai lệch.")
    print("  Mỗi cặp S2 đo 2/48 quan hệ. 46 quan hệ chưa đo không được tính là khớp.")
    print("  Tỷ lệ trên tính theo số lần thử, không phải thời gian.")


def large_results(data):
    check(data["reducedComplete"] and not data["originalComplete"] and
          data["planned"] == data["measured"] == 12 and data["originalPlanned"] == 90,
          "Unexpected schedule")
    schedule = []
    for block in data["strata"]:
        for row in block["matched"]["rows"]:
            schedule.append({k: row[k] for k in ("round", "index", "key", "order")})
    check(len(schedule) == len(data["series"]) == 12 and
          len({(r["round"], r["index"]) for r in schedule}) == 12 and
          all(row in data["series"] for row in schedule), "Unexpected pairs")
    print("\nRQ2 | 57 Pod mỗi ứng dụng, lịch rút gọn 12/90 cặp")
    check([s["teastoreImageLimitMiB"] for s in data["strata"]] == [768, 1536], "Memory")
    for block, size in zip(data["strata"], (2, 10), strict=True):
        rows = block["matched"]["rows"]
        check(len(rows) == size, "Group size")
        reductions = {}
        hits = 0
        for row in rows:
            drift = row["referenceDrift"]
            check(drift == row["selectedDrift"] and len(drift) <= 1 and
                  all(v == "under-permission" for v in drift.values()), "Detection differs")
            hits += bool(drift)
            pair = row["large"]
            check(pair["fullSeconds"] > 0 and pair["selectedSeconds"] > 0, "Time")
            pct = 100 * (1 - pair["selectedSeconds"] / pair["fullSeconds"])
            check(abs(pct - pair["timePct"]) < 1e-6, "Reduction differs")
            reductions.setdefault(row["key"].split("/")[0], []).append(pct)
        check(hits == block["overall"]["directionHits"] and
              size - hits == block["overall"]["noReferenceDriftPairs"], "Drift count")
        print(f"  teastore-image {block['teastoreImageLimitMiB']} MiB | {hits} lượt thiếu quyền, "
              f"{size-hits} đối chứng. Kết quả hai cách trùng nhau.")
        for name, app in (("TeaStore", "teastore"), ("Online Boutique", "online-boutique")):
            values = reductions[app]
            check(len(values) == size // 2, "Unbalanced sample")
            metric = "giảm thời gian" if len(values) == 1 else "trung vị mức giảm thời gian"
            print(f"    {name}: {len(values)} cặp, {metric} {median(values):.2f}%")
    print("  Chỉ tính thời gian chạy lệnh kiểm thử. Chưa đánh giá thừa quyền ở mức lớn.")


def defense():
    from scripts.rq3_stage_audit import summarize
    final_results()
    large_results(read(DOCS / "large-progress.json"))
    print("\nRQ3 | Bản vá đã kiểm chứng trên Ledger và Relay")
    results = summarize()
    for method, label in (("rule", "Quy tắc"), ("qwen", "Qwen3"),
                          ("retrieval", "Qwen3 có truy xuất"), ("coder", "Qwen2.5-Coder"),
                          ("gemini", "Gemini")):
        r = results[method]
        print(f"  {label}: {r['verified']}/{r['candidates']} đạt, "
              f"{r['screenedOut']} bị loại trước khi gửi Kubernetes.")
    print("  Chỉ kết luận trong phạm vi TAM. Người duyệt quyết định áp dụng.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--case", choices=(*CASES, "defense", "both", "plans", "ec2", "rollback", "rq1"), default="blocked")
    parser.add_argument("--pause", action="store_true")
    parser.add_argument("--historical", action="store_true", help="Xem các đợt S2 sơ bộ")
    args = parser.parse_args()
    print("NETPOLGUARD | Phát lại ngoại tuyến. Không gọi dịch vụ, không sửa cụm.")
    if args.case == 'defense':
        defense()
        return
    if args.case == 'rq1':
        from scripts.demo_rq1 import replay
        replay(args.data / 'rq1.json')
        return
    if args.case == 'rollback':
        for app in ("teastore", "online-boutique"):
            rollback_case(args.data / "rollback" / app, app)
        print("Khôi phục để kiểm chứng lỗi xuất hiện lại. Không tự động triển khai bản vá.")
        if (args.data / "protocol").is_dir():
            protocol_example(args.data / "protocol")
        return
    if args.case == 'ec2':
        ec2_case(args.data / 'ec2.json')
        if (args.data / 's2.json').is_file():
            s2_case(args.data / 's2.json')
        return
    if args.case != 'plans':
        for case in CASES if args.case == "both" else [args.case]:
            example(args.data, case, args.pause)
            if args.pause:
                input("Enter để tiếp tục... ")
    selection()
    totals()
    if args.historical:
        s2_totals()
    else:
        final_results()


if __name__ == "__main__":
    main()
