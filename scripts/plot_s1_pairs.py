"""Plot observed S1 pair reductions. Requires matplotlib only for figure export."""
import csv
from math import isclose, isfinite
from pathlib import Path
from statistics import median

SOURCE = Path(__file__).resolve().parents[1] / 'docs/experiments/ec2-180/pairs.csv'


def groups(rows, scale):
    values = {}
    for r in rows:
        if r['profile'] != scale:
            continue
        app = r['application']
        full, selected = float(r['full_seconds']), float(r['change_seconds'])
        if not (isfinite(full) and isfinite(selected) and full > 0 and selected > 0):
            raise ValueError('Invalid elapsed time')
        pct = 100 * (1 - selected / full)
        if not isclose(pct, float(r['reductionPct']), abs_tol=1e-8):
            raise ValueError('Inconsistent pair')
        key = (r['case'], int(r['round']))
        bucket = values.setdefault(app, {})
        if key in bucket:
            raise ValueError('Duplicate pair')
        bucket[key] = pct
    if set(values) != {'teastore', 'online-boutique'}:
        raise ValueError('Expected two applications')
    for bucket in values.values():
        cases = {case for case, _ in bucket}
        if len(cases) != 9 or set(bucket) != {(c, i) for c in cases for i in range(1, 6)}:
            raise ValueError('Expected five rounds per case')
    return {app: sorted(v.values()) for app, v in values.items()}


def fmt(x):
    return f'{x:.2f}'.replace('.', ',') + '%'


def plot(output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    with SOURCE.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.8))
    fig.subplots_adjust(left=.105, right=.97, top=.91, bottom=.13, hspace=.52)
    for ax, scale, title in zip(axes, ('small', 'medium'), ('Quy mô nhỏ', 'Quy mô vừa')):
        data = groups(rows, scale)
        middle = median(data['teastore'] + data['online-boutique'])
        ax.set(xlim=(-3, 67), ylim=(-2, 48), yticks=[1, 15, 30, 45], xticks=range(0, 70, 10))
        ax.set_title(title, loc='left', weight='bold')
        ax.set_ylabel('Thứ hạng trong nhóm')
        ax.spines[['top', 'right']].set_visible(False)
        ax.grid(color='#dddddd', lw=.6)
        ax.set_axisbelow(True)
        ax.axvline(middle, ls='--', lw=1.3, color='#505765')
        ax.text(middle, 23, 'Trung vị gộp\n' + fmt(middle), ha='center', va='center',
                color='#383e4a', bbox=dict(facecolor='white', edgecolor='none'))
        for app, name, color, marker, dx, align in (
                ('teastore', 'TeaStore', '#005777', 'o', 2, 'left'),
                ('online-boutique', 'Online Boutique', '#9c420a', '^', -2, 'right')):
            x = data[app]
            ax.scatter(x, range(1, 46), s=12, color=color, marker=marker, linewidths=0)
            ax.text(median(x) + dx, 36 if dx > 0 else 9, name + '\n' + fmt(median(x)),
                    ha=align, va='center', color=color, weight='bold')
    axes[-1].set_xlabel('Mức giảm thời gian của từng cặp so với toàn ma trận (%)')
    with output.open('xb') as stream:
        fig.savefig(stream, format='png', dpi=300)
    plt.close(fig)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    plot(parser.parse_args().output)
