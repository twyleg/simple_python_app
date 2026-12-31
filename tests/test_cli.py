# Copyright (C) 2024 twyleg
# fmt: off
import argparse
from pathlib import Path

import pytest

from simple_python_app.generic_application import GenericApplication

from fixtures import print_tmp_path, valid_custom_logging_config, project_dir

#
# General naming convention for unit tests:
#               test_INITIALSTATE_ACTION_EXPECTATION
#


FILE_DIR = Path(__file__).parent


class ExitAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        parser.exit(int(values))


class BaseTestApplication(GenericApplication):
    def __init__(self, **kwargs):
        super().__init__(
            application_name="test_application",
            version="0.0.1",
            logging_init_default_logging_enabled=False,  # Caution: This is necessary because otherwise log init will
            logging_init_custom_logging_enabled=False,   # remove pytest handler and caplog won't work.
            application_config_init_enabled=False,
            **kwargs
        )

        self.run_called = False

    def add_arguments(self, argparser: argparse.ArgumentParser) -> None:
        argparser.add_argument("--mode", choices=["fast", "slow"])
        argparser.add_argument("--exit-code", action=ExitAction)

    def run(self, args: argparse.Namespace) -> None:
        self.run_called = True


class TestCli:
    def test_NoArgument_Started_SuccessfullReturnCode(self, caplog, project_dir):
        test_app = BaseTestApplication()
        assert test_app.start([]) == 0
        assert test_app.run_called

    @pytest.mark.parametrize("option, output", [("--help", "--mode"), ("--version", "0.0.1")])
    def test_HelpOrVersion_Started_PrintsAndReturnsZeroWithoutRunning(self, option, output, capsys, project_dir):
        test_app = BaseTestApplication()
        assert test_app.start([option]) == 0
        assert not test_app.run_called
        assert output in capsys.readouterr().out

    def test_CustomParserExit_Started_ReturnsExitCodeWithoutRunning(self, project_dir):
        test_app = BaseTestApplication()
        assert test_app.start(["--exit-code", "7"]) == 7
        assert not test_app.run_called

    @pytest.mark.parametrize("argv, offending_arg", [
        (["--mode", "fast", "--typo"], "--typo"),
        (["extra"], "extra"),
        (["--mode", "invalid"], "invalid"),
        (["--mode"], "--mode"),
        (["--verbose", "--quiet"], "--quiet"),
    ])
    def test_InvalidArguments_Started_ReportsErrorAndReturnsTwoWithoutRunning(self, argv, offending_arg, capsys, project_dir):
        test_app = BaseTestApplication()
        assert test_app.start(argv) == 2
        assert not test_app.run_called
        assert offending_arg in capsys.readouterr().err
