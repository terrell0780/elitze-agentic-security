import importlib.util, os, subprocess, tempfile, unittest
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
   root=Path(d); token="ghp"+"_"+"abcdefghijklmnopqrstuvwxyz123456"
   (root/"config.yml").write_text("token: "+token)
   report=str(agent.audit(root))
   self.assertNotIn(token,report)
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
 def test_secure_local_configuration_requires_gitignore(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); subprocess.run(["git","init","-q"],cwd=root,check=True)
   (root/".gitignore").write_text(".env.*\n")
   secret="local-test-value"
   agent.configure_secret(root,"SERVICE_TOKEN",Path(".env.local"),secret)
   target=root/".env.local"
   self.assertIn("SERVICE_TOKEN=local-test-value",target.read_text())
   self.assertEqual(target.stat().st_mode & 0o777,0o600)
 def test_rejects_public_client_secret_name(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)
   with self.assertRaises(ValueError): agent.configure_secret(root,"NEXT_PUBLIC_API_KEY",Path(".env.local"),"value")
if __name__=="__main__": unittest.main()
