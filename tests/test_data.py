import sys
import unittest
from unittest.mock import Mock, patch

from click.testing import CliRunner

from stata_cli.engine import StataEngine
from stata_cli.main import cli

try:
    import pandas as pd
except ImportError:
    pd = None


class RowsTest(unittest.TestCase):
    def test_reject_invalid_rows(self):
        self.assertEqual(CliRunner().invoke(cli, ["data", "--rows", "0"]).exit_code, 2)


@unittest.skipUnless(pd is not None, "Install stata-cli[data] to test DataFrame previews")
class DataTests(unittest.TestCase):
    def setUp(self):
        self.engine = StataEngine("")
        self.engine._initialized = True
        self.stata = self.engine._stata = Mock()
        self.sfi = Mock()
        self.sfi.Data.getObsTotal.return_value = 2000000
        self.frame = self.sfi.Frame.connect.return_value
        self.frame.getObsTotal.return_value = 1000000
        modules = patch.dict(sys.modules, sfi=self.sfi)
        modules.start()
        self.addCleanup(modules.stop)

    def test_filtered_transfer_is_bounded(self):
        def read_frame(name, obs):
            self.sfi.Frame.connect.assert_called_once_with(name)
            self.assertEqual(obs, range(2))
            gen = self.stata.run.call_args_list[1].args[0]
            index_column = gen.split("gen long ")[1].split()[0]
            return pd.DataFrame({"_orig_obs": ["a", "b"], index_column: [2, 7]})

        self.stata.pdataframe_from_frame.side_effect = read_frame
        result = self.engine.get_data("price > 5000", 2)
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(result["index"], [2, 7])
        self.assertEqual(result["columns"], ["_orig_obs"])
        self.assertEqual(result["data"], [["a"], ["b"]])
        self.assertEqual(result["displayed_rows"], 2)
        self.assertEqual(result["total_rows"], 1000000)
        self.assert_cleanup()

    def test_empty_filter_skips_transfer(self):
        self.frame.getObsTotal.return_value = 0
        result = self.engine.get_data("0", 3)
        self.stata.pdataframe_from_frame.assert_not_called()
        self.assertEqual(result["total_rows"], 0)
        self.assertEqual(result["rows"], 0)
        self.assert_cleanup()

    def test_cleanup_after_failure(self):
        self.stata.pdataframe_from_frame.side_effect = ValueError("cannot read")
        self.assertEqual(self.engine.get_data("1", 2)["error"], "cannot read")
        self.assert_cleanup()

    def assert_cleanup(self):
        name = self.sfi.Frame.connect.call_args.args[0]
        self.stata.run.assert_called_with(f"capture frame drop {name}", inline=False, echo=False)

    def test_unfiltered_rows_below_100(self):
        self.stata.pdataframe_from_data.return_value = pd.DataFrame({"x": [1]})
        result = self.engine.get_data(max_rows=1)
        self.stata.pdataframe_from_data.assert_called_once_with(obs=range(1))
        self.assertEqual(result["max_rows"], 1)
        self.assertEqual(result["total_rows"], 2000000)
        self.assertEqual(result["index"], [0])


class StoredResultsTests(unittest.TestCase):
    def test_macro_fallback_does_not_load_matrix_values(self):
        engine = StataEngine("")
        sfi = Mock()
        del sfi.SFIToolkit.listReturn
        names = {"e(scalars)": "N r2", "e(matrices)": "V b", "e(macros)": "cmd", "s(macros)": "varlist"}
        sfi.SFIToolkit.macroExpand.side_effect = lambda expr: names.get(expr[3:-1], "")
        sfi.Scalar.getValue.side_effect = {"e(N)": 74, "e(r2)": 0.5}.__getitem__
        sfi.Macro.getGlobal.side_effect = {"e(cmd)": "regress", "s(varlist)": "price"}.__getitem__
        with patch.dict(sys.modules, sfi=sfi):
            engine._capture_stored_results()
        self.assertEqual(engine._last_e["N"], 74)
        self.assertEqual(engine._last_e["cmd"], "regress")
        self.assertIn("matrix:V", engine._last_e)
        self.assertEqual(engine._last_s["varlist"], "price")
        sfi.Matrix.get.assert_not_called()
