"""Build a new immutable corpus directory; existing output is never overwritten."""
import argparse
import json
from netpolguard.mutations import build_corpus, verify_corpus, write_corpus

parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
args = parser.parse_args()
corpus = build_corpus()
write_corpus(corpus, args.output)
print(json.dumps(verify_corpus(corpus), indent=2))
