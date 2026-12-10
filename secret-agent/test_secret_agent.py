import importlib.util, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("agent",Path(__file__).with_name("elitze_secrets_agent.py"))
agent=importlib.util.module_from_spec(spec); spec.loader.exec_module(agent)
class Tests(unittest.TestCase):
 def test_reference_detection(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); (root/"app.js").write_text("const x = process.env.PAYMENT_API_KEY;")
   report=agent.audit(root)
   self.assertIn("PAYMENT_API_KEY",report["detected_environment_variables"])
   self.assertEqual(report["environment_status"]["PAYMENT_API_KEY"],"missing")
 def test_secret_values_are_redacted(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); (root/"config.yml").write_text("token: ghp_abcdefghijklmnopqrstuvwxyz123456")
   report=str(agent.audit(root))
   self.assertNotIn("ghp_abcdefghijklmnopqrstuvwxyz123456",report)
   self.assertIn("possible_exposed_secret",report)
 def test_template_contains_names_only(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); (root/"main.py").write_text('os.getenv("SERVICE_TOKEN")')
   report=agent.audit(root); output=root/".env.example"; agent.write_template(report,output)
   self.assertIn("SERVICE_TOKEN=",output.read_text())
 def test_no_implicit_overwrite(self):
  with tempfile.TemporaryDirectory() as d:
   output=Path(d)/".env.example"; output.write_text("KEEP=1")
   with self.assertRaises(FileExistsError): agent.write_template({"detected_environment_variables":[]},output)
   self.assertEqual(output.read_text(),"KEEP=1")
if __name__=="__main__": unittest.main()
