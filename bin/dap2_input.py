import import_declare_test

import sys
import json
import os
import subprocess
import platform

from splunklib import modularinput as smi
from splunktaucclib.modinput_wrapper import base_modinput as base_mi

bin_dir = os.path.dirname(os.path.abspath(__file__))
app_name = os.path.basename(os.path.dirname(bin_dir))


class ModInputDAP2_INPUT(base_mi.BaseModInput):

    def __init__(self):
        use_single_instance = False
        super(ModInputDAP2_INPUT, self).__init__(app_name, "dap2_input", use_single_instance)
        self.global_checkbox_fields = None

    def get_scheme(self):
        scheme = smi.Scheme('dap2_input')
        scheme.description = 'dap2_input'
        scheme.use_external_validation = True
        scheme.streaming_mode_xml = True
        scheme.use_single_instance = False

        scheme.add_argument(smi.Argument('name', title='Name', description='Name', required_on_create=True))
        scheme.add_argument(smi.Argument('dap2_type', required_on_create=True))
        scheme.add_argument(smi.Argument('account', required_on_create=True))
        return scheme

    def validate_input(self, definition):
        """validate the input stanza"""
        """Implement your own validation logic to validate the input stanza configurations"""
        pass

    def get_app_name(self):
        return "app_name"

    @staticmethod
    def get_bundled_node_path(app_root):
        if sys.platform.startswith("win"):
            return os.path.join(app_root, "windows_x86_64", "bin", "node.exe")

        if sys.platform.startswith("linux"):
            arch = platform.machine().lower()
            if arch in ("x86_64", "amd64"):
                return os.path.join(app_root, "linux_x86_64", "bin", "node")
            if arch in ("aarch64", "arm64"):
                return os.path.join(app_root, "linux_aarch64", "bin", "node")
            return None

        return None

    def collect_events(helper, ew):
        bin_path = os.path.dirname(os.path.abspath(__file__))
        app_root = os.path.dirname(bin_path)

        dap2_type = helper.get_arg('dap2_type')
        if dap2_type == 'incrementals':
            file_path = os.path.join(bin_path, "DAP-nodescripts-beta-main", "allIncrementals-beta.js")
        elif dap2_type == 'snapshots':
            file_path = os.path.join(bin_path, "DAP-nodescripts-beta-main", "allSnapshots-beta.js")
        else:
            helper.log_error(f"Invalid dap2_type: {dap2_type}")
            return

        node_path = ModInputDAP2_INPUT.get_bundled_node_path(app_root)
        if not node_path:
            helper.log_error(f"Unsupported OS/architecture for bundled Node. platform={sys.platform}, arch={platform.machine()}")
            return

        if not os.path.isfile(node_path):
            helper.log_error(f"Bundled Node.js not found at: {node_path}")
            return

        if not os.path.isfile(file_path):
            helper.log_error(f"Node.js script not found at: {file_path}")
            return

        # Only for non-Windows
        if not sys.platform.startswith("win"):
            try:
                subprocess.run(["chmod", "u+rx", file_path], check=True)
            except subprocess.CalledProcessError as e:
                helper.log_error(f"Could not set JS file permissions: {e}")

            try:
                subprocess.run(["chmod", "u+rx", node_path], check=True)
            except subprocess.CalledProcessError as e:
                helper.log_error(f"Could not set Node binary permissions: {e}")

        dap_URL = helper.get_arg("dap_URL")
        CD2ClientID = helper.get_arg("CD2ClientID")
        CD2Secret = helper.get_arg("CD2Secret")
        sleepMilliseconds = helper.get_arg("sleepMilliseconds")
        maxSimultaneousQueries = helper.get_arg("maxSimultaneousQueries")
        topFolder = helper.get_arg("topFolder")

        log_path = os.path.join(os.environ.get("SPLUNK_HOME", ""), "var", "log", "splunk", "dap2.log")

        try:
            # 11/25/26 The script's output (stdout and stderr, in the order it is written) goes to dap2.log while the
            # script runs, instead of all at once (stdout first, then stderr) after it ends. The script itself logs its
            # run START and END lines (including its node version), and timestamps each line.
            helper.log_info(f"Starting the '{dap2_type}' nodejs code using bundled Node. Check dap2.log for details.")
            with open(log_path, "a", encoding="utf-8") as dap2_log:
                result = subprocess.run(
                    [node_path, file_path, dap_URL, CD2ClientID, CD2Secret, sleepMilliseconds, maxSimultaneousQueries, topFolder],
                    stdout=dap2_log,
                    stderr=subprocess.STDOUT
                )
            helper.log_info(f"The '{dap2_type}' nodejs code ended with exit code {result.returncode}. Check dap2.log for details.")
        except Exception as e:
            helper.log_error(f"Failed running Node script: {e}")

        # 11/25/26 'node --version' is no longer logged separately: the script's START line includes it

    def get_account_fields(self):
        account_fields = []
        return account_fields


    def get_checkbox_fields(self):
        checkbox_fields = []
        return checkbox_fields


    def get_global_checkbox_fields(self):
        if self.global_checkbox_fields is None:
            checkbox_name_file = os.path.join(bin_dir, 'global_checkbox_param.json')
            try:
                if os.path.isfile(checkbox_name_file):
                    with open(checkbox_name_file, 'r') as fp:
                        self.global_checkbox_fields = json.load(fp)
                else:
                    self.global_checkbox_fields = []
            except Exception as e:
                self.log_error('Get exception when loading global checkbox parameter names. ' + str(e))
                self.global_checkbox_fields = []
        return self.global_checkbox_fields


if __name__ == '__main__':
    exit_code = ModInputDAP2_INPUT().run(sys.argv)
    sys.exit(exit_code)