import os
import unittest

import pandas

from pysqa import QueueAdapter


class TestLsfQueueAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = os.path.dirname(os.path.abspath(__file__))
        cls.lsf = QueueAdapter(directory=os.path.join(cls.path, "../../static/lsf"))

    def test_config(self):
        self.assertEqual(self.lsf.config["queue_type"], "LSF")
        self.assertEqual(self.lsf.config["queue_primary"], "lsf")

    def test_list_clusters(self):
        self.assertEqual(self.lsf.list_clusters(), ["default"])

    def test_ssh_delete_file_on_remote(self):
        self.assertEqual(self.lsf.ssh_delete_file_on_remote, True)

    def test_job_submission_template(self):
        template = (
            "#!/bin/bash\n#BSUB -J job.py\n#BSUB -o time.out\n#BSUB -n 10\n#BSUB -cwd .\n"
            "#BSUB -e error.out\n#BSUB -W 4320\n\npython test.py"
        )
        self.assertEqual(
            self.lsf._adapter._job_submission_template(command="python test.py"),
            template,
        )

    def test_default_template(self):
        lsf = QueueAdapter(queue_type="lsf")
        with self.subTest("only the default arguments"):
            self.assertEqual(
                lsf._adapter._job_submission_template(command="python test.py"),
                "#!/bin/bash\n#BSUB -J pysqa\n#BSUB -o time.out\n#BSUB -n 1\n"
                "#BSUB -cwd .\n#BSUB -e error.out\n\npython test.py",
            )
        with self.subTest("run time in minutes"):
            for run_time_max, minutes in [(30, 1), (3600, 60), (259200, 4320)]:
                self.assertIn(
                    f"#BSUB -W {minutes}\n",
                    lsf._adapter._job_submission_template(
                        command="python test.py", run_time_max=run_time_max
                    ),
                )
        with self.subTest("queue"):
            self.assertIn(
                "#BSUB -q normal\n",
                lsf._adapter._job_submission_template(
                    command="python test.py", partition="normal"
                ),
            )
        with self.subTest("dependencies"):
            self.assertIn(
                '#BSUB -w "done(12)"\n',
                lsf._adapter._job_submission_template(
                    command="python test.py", dependency_list=[12]
                ),
            )
            self.assertIn(
                '#BSUB -w "done(12) && done(34)"\n',
                lsf._adapter._job_submission_template(
                    command="python test.py", dependency_list=[12, 34]
                ),
            )

    def test_interfaces(self):
        self.assertEqual(self.lsf._adapter._commands.submit_job_command, ["bsub"])
        self.assertEqual(self.lsf._adapter._commands.delete_job_command, ["bkill"])
        self.assertEqual(
            self.lsf._adapter._commands.get_queue_status_command, ["bjobs"]
        )

    def test__list_command_to_be_executed(self):
        with self.subTest("lsf"):
            self.assertEqual(
                self.lsf._adapter._list_command_to_be_executed("here"),
                ["bsub", "here"],
            )
        with self.subTest("lsf with dependency"):
            self.assertRaises(
                TypeError,
                self.lsf._adapter._list_command_to_be_executed,
                [],
                "here",
            )

    def test_get_job_id_from_output(self):
        self.assertEqual(
            self.lsf._adapter._commands.get_job_id_from_output(
                "Job <5136563> is submitted to default queue <normal>."
            ),
            5136563,
        )

    def test_convert_queue_status_sge(self):
        with open(
            os.path.join(self.path, "../../static/lsf", "bjobs_output"), "r"
        ) as f:
            content = f.read()
        df = pandas.DataFrame(
            {
                "jobid": [5136563, 5136570, 5136571],
                "user": ["testuse"] * 3,
                "jobname": ["pi_None"] * 3,
                "status": ["running"] * 3,
            }
        )
        self.assertTrue(
            df.equals(
                self.lsf._adapter._commands.convert_queue_status(
                    queue_status_output=content
                )
            )
        )

    def test_convert_queue_status_pending(self):
        # Example from the bjobs manual, EXEC_HOST is empty for pending jobs.
        content = """\
JOBID   USER    STAT  QUEUE      FROM_HOST   EXEC_HOST   JOB_NAME   SUBMIT_TIME
113     user1   PEND  normal     hostA                   myjob     Jun 17 16:15
111     user2   RUN   normal     hostA       hostA       myjob     Jun 14 15:13
"""
        df = self.lsf._adapter._commands.convert_queue_status(
            queue_status_output=content
        )
        self.assertEqual(df.jobid.tolist(), [113, 111])
        self.assertEqual(df.jobname.tolist(), ["myjob", "myjob"])
        self.assertEqual(df.status.tolist(), ["pending", "running"])
