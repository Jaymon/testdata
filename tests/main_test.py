# -*- coding: utf-8 -*-
import argparse
from io import StringIO
from unittest.mock import patch

from testdata.base import TestData
from testdata.server import TestDataServer
from testdata.__main__ import (
    application,
    ApplicationParser,
    FunctionParser,
)

from . import TestCase


class ApplicationTest(TestCase):
    def test_async_method(self):
        class AsyncCLIData(TestData):
            async def get_cli_total(self, a, b):
                """Sum two integers."""
                return a + b

        self.addCleanup(TestData.delete_class, AsyncCLIData)
        argv = ["testdata", "get_cli_total", "2", "--b", "3"]
        output = StringIO()
        with patch("sys.argv", argv), patch("sys.stdout", output):
            self.assertIsNone(application())
        self.assertEqual("5", output.getvalue().strip())

    def test_serve_async_method(self):
        async def callback():
            return 42

        results = []

        def serve_once(server):
            results.append(server.run_method(callback))

        argv = ["testdata", "serve", "--hostname", "127.0.0.1", "--port", "0"]
        with patch.object(TestDataServer, "serve_forever", serve_once):
            with patch("sys.argv", argv), patch("sys.stdout", StringIO()):
                application()
        self.assertEqual([42], results)


class ApplicationParserTest(TestCase):
    def test_parse(self):
        p = ApplicationParser()

        parsed = p.parse_args(["get_int", "--max_size", "700"])
        self.assertEqual("700", parsed.max_size)
        self.assertEqual(1, parsed.min_size)
        return

        parsed = p.parse_args(["get_int"])
        for name in ["min_size", "max_size"]:
            self.assertTrue(name in parsed)

        parsed = p.parse_args(["get_int", "500", "600"])
        self.assertEqual("500", parsed.min_size)
        self.assertEqual("600", parsed.max_size)


class FunctionParserTest(TestCase):
    def test_default_positional_optional(self):
        def foo(bar=1):
            pass

        p = FunctionParser(foo, exit_on_error=False)
        parsed = p.parse_args(["foo", "--bar", "2"])
        self.assertEqual("2", parsed.bar)

        parsed = p.parse_args(["foo", "3"])
        self.assertEqual("3", parsed.bar)

        with self.assertRaises((argparse.ArgumentError, SystemExit)):
            p.parse_args(["foo", "--bar", "3", "4"])

