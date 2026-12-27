"""Check the packaged offline viewer against unmodified RQ1 inputs."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.package_rq1_review import package


@unittest.skipUnless(shutil.which("node"), "Node.js required for offline viewer test")
class ReviewViewer(unittest.TestCase):
    def test_both_slots_all_cases(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "packets"
            package(root)
            for slot in ("slot-1", "slot-2"):
                with ZipFile(root / (slot + ".zip")) as z:
                    for app in ("teastore", "online-boutique"):
                        page = z.read(app + ".html").decode()
                        self.assertIn('<select id="source">\n<option value="all-after">', page)
                        data = page.split('id="payload">')[1].split("</script>")[0]
                        render = page[page.index("function show(){"):page.index('$("source").onchange')]
                        code = """
const assert=require('node:assert/strict');
const {template:form, files}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const original=structuredClone(files);
const elements={source:{},path:{},doc:{}}, $=k=>elements[k];
let index=0;
""" + render + """
assert.equal(form.cases.length,9);
for (const c of form.cases){
 const after=c.caseId+'/after.json';
 assert.ok(Object.values(c.independentLabels).every(v=>v===null));
 for (const [mode,key] of [['all-after',after],['all-before','baseline.json'],
         ['after',after],['baseline.json','baseline.json'],['tam.json','tam.json']]){
   elements.source.value=mode;
   show();
   const expected=structuredClone(original[key]);
   if(mode.startsWith('all-')){
     expected.items.unshift(...original['control-policies.json'].items);
     assert.ok(expected.items.some(p=>p.metadata.name==='npg-witness-access'));
   }
   assert.deepEqual(JSON.parse(elements.doc.textContent),expected);
   assert.ok(elements.path.textContent.includes(key));
 }
 index++;
}
assert.deepEqual(files,original);
"""
                        subprocess.run(["node", "-e", code], input=data.encode(), check=True)
