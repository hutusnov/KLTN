"""Score a validated comparator report on every declared TAM relation.

Unreviewed cases can only produce explicitly diagnostic scores. These are not
evidence of detector accuracy. Invalid API controls have no connectivity score.
"""
from collections import Counter
from netpolguard.oam import tam_digest


def score_case(tam, case, report, *, diagnostic=False):
    if not case['expected']['apiValid']:
        raise ValueError('Invalid API case is outside connectivity metrics')
    if report.get('status') == 'invalid' or report.get('issues'):
        raise ValueError('Invalid comparator report cannot be scored')
    digest = tam_digest(tam)
    if case['tamSha256'] != digest or report.get('tamSha256') != digest:
        raise ValueError('TAM digest mismatch')
    reviewed = (case['review'].get('decision') == 'accepted'
                and case['review'].get('evaluationEligible') is True
                and len(set(case['review'].get('reviewers', []))) >= 2)
    if not reviewed and not diagnostic:
        raise ValueError('Independent review is pending; only diagnostic scoring is allowed')
    truth = case['expected']['labels']
    if set(truth) != {r['id'] for r in tam['relations']}:
        raise ValueError('Ground truth must cover exactly all TAM relations')
    valid = {'match', 'over-permission', 'under-permission'}
    if set(truth.values()) - valid:
        raise ValueError('Invalid ground-truth class')
    predictions = {}
    for row in report.get('relations', []):
        rid = row['relationId']; classification = row['classification']
        if rid not in truth or rid in predictions or classification not in valid | {'untested','inconclusive'}:
            raise ValueError('Invalid or duplicated comparator relation')
        predictions[rid] = classification
    counts = Counter(); classes = {k:Counter() for k in ('over-permission','under-permission')}
    rows = []
    for rid, expected in truth.items():
        predicted = predictions.get(rid, 'untested')
        positive, alert = expected != 'match', predicted in classes
        outcome = ('TP' if positive else 'FP') if alert else ('FN' if positive else 'TN')
        counts[outcome] += 1
        if predicted in ('untested','inconclusive'): counts[predicted] += 1
        if positive and alert and expected != predicted: counts['wrongDirection'] += 1
        for name, counter in classes.items():
            counter[('TP' if expected == name else 'FP') if predicted == name else ('FN' if expected == name else 'TN')] += 1
        rows.append({'relationId':rid,'expected':expected,'predicted':predicted,'detectionOutcome':outcome})

    def metrics(counter):
        tp, fp, fn, tn = (counter[k] for k in ('TP','FP','FN','TN'))
        def ratio(n,d): return n/d if d else None
        return {'TP':tp,'FP':fp,'FN':fn,'TN':tn,'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),
                'f1':ratio(2*tp,2*tp+fp+fn),'fpr':ratio(fp,fp+tn)}
    return {'caseId':case['id'],'scope':'all-declared-TAM-relations','mode':'diagnostic' if diagnostic else 'reviewed-case-score',
            'mainEvaluationEligible':False if diagnostic else reviewed,
            'detection':metrics(counts),'byClass':{k:metrics(v) for k,v in classes.items()},
            'untested':counts['untested'],'inconclusive':counts['inconclusive'],'wrongDirection':counts['wrongDirection'],
            'observationCoverage':(len(truth)-counts['untested']-counts['inconclusive'])/len(truth),
            'tnMeaning':'No alert on a negative relation; untested TN is not a connectivity pass.', 'relations':rows}
