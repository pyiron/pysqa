import os
import unittest

import pandas
from pysqa import QueueAdapter


try:
    import flux

    skip_flux_test = False
except ImportError:
    skip_flux_test = True


@unittest.skipIf(
    skip_flux_test, "Flux is not installed, so the flux tests are skipped."
)
class TestFluxQueueAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = os.path.dirname(os.path.abspath(__file__))
        cls.flux = QueueAdapter(directory=os.path.join(cls.path, "../../static/flux"))

    def test_config(self):
        self.assertEqual(self.flux.config["queue_type"], "FLUX")
        self.assertEqual(self.flux.config["queue_primary"], "flux")

    def test_list_clusters(self):
        self.assertEqual(self.flux.list_clusters(), ["default"])

    def test_remote_flag(self):
        self.assertFalse(self.flux._adapter.remote_flag)

    def test_ssh_delete_file_on_remote(self):
        self.assertEqual(self.flux.ssh_delete_file_on_remote, True)

    def test_interfaces(self):
        self.assertEqual(
            self.flux._adapter._commands.submit_job_command, ["flux", "batch"]
        )
        self.assertEqual(
            self.flux._adapter._commands.delete_job_command, ["flux", "cancel"]
        )
        self.assertEqual(
            self.flux._adapter._commands.get_queue_status_command,
            ["flux", "jobs", "-a", "--no-header"],
        )

    def test_convert_queue_status_slurm(self):
        with open(os.path.join(self.path, "../../static/flux", "flux_jobs"), "r") as f:
            content = f.read()
        df = pandas.DataFrame(
            {
                "jobid": [1125147213824, 1109007532032, 1092532305920],
                "user": ["dahn", "dahn", "dahn"],
                "jobname": ["sleep_batc", "sleep_batc", "sleep_batc"],
                "status": ["running", "running", "running"],
            }
        )
        self.assertTrue(
            df.equals(
                self.flux._adapter._commands.convert_queue_status(
                    queue_status_output=content
                )
            )
        )

    def test_convert_queue_status_states(self):
        content = """\
    ƒ2DDYz8F dahn     dep         D             -        - depends:after-success=43922751488
    ƒ29vJamm dahn     running     R      1      1   13.46s node1
    ƒ26YcDaF dahn     cancelled  CA      1      1   8.430s node1
    ƒ234yuFM dahn     timeout    TO      1      1   1.000s node1
     ƒyG5kFy dahn     failed      F      1      1   1.021s node1
     ƒuUfaYw dahn     ok         CD      1      1   1.056s node1
     ƒYLbpVm dahn     priority    P      1      -        -
     ƒdAoUkw dahn     held        S      1      -        - held
"""
        df = self.flux._adapter._commands.convert_queue_status(
            queue_status_output=content
        )
        self.assertEqual(
            dict(zip(df["jobname"], df["status"])),
            {
                "dep": "pending",
                "running": "running",
                "cancelled": "error",
                "timeout": "error",
                "failed": "error",
                "ok": "finished",
                "priority": "pending",
                "held": "pending",
            },
        )

    def test_submit_job(self):
        def execute_command(
            commands,
            working_directory=None,
            split_output=True,
            shell=False,
            error_filename="pysqa.err",
        ):
            return "ƒWZEQa8X\n"

        flux_tmp = QueueAdapter(
            directory=os.path.join(self.path, "../../static/flux"),
            execute_command=execute_command,
        )
        self.assertEqual(
            flux_tmp.submit_job(
                queue="flux",
                job_name="test",
                working_directory=".",
                cores=4,
                command="echo hello",
            ),
            1125147213824,
        )
        with open("run_queue.sh") as f:
            output = f.read()
        content = """\
#!/bin/bash
# flux: --job-name=test
# flux: --env=CORES=4
# flux: --output=time.out
# flux: --error=error.out
# flux: --nslots=4
# flux: --time-limit=172800s

echo hello"""
        self.assertEqual(content, output)
        os.remove("run_queue.sh")

