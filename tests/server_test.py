# -*- coding: utf-8 -*-

import asyncio

from testdata.base import TestData
from testdata.compat import *
from testdata.config import environ
from testdata.server import TestDataServer, Server

from . import TestCase, testdata


class FileserverTest(TestCase):
    def test_close(self):
        content = testdata.get_unicode_words()
        server = testdata.create_fileserver({
            "foo.txt": content
        })

        with server:
            pass

    def test_alternate_args(self):
        text = testdata.get_words()

        server = testdata.create_fileserver(text)
        with server:
            res = testdata.fetch(server)
            self.assertEqual(text, res.text)

        server = testdata.create_fileserver([text])
        with server:
            res = testdata.fetch(server)
            self.assertEqual(text, res.text)

    def test_serve_1(self):
        server = testdata.create_fileserver({
            "foo.txt": ["foo"],
            "bar.txt": ["bar"],
        })

        server.start()
        res = testdata.fetch(server.url("foo.txt"))
        self.assertEqual("foo", res.text)
        server.stop()

        with server:
            res = testdata.fetch(server.url("bar.txt"))
            self.assertEqual("bar", res.text)

        with testdata.create_fileserver({"che.txt": ["che"]}) as s:
            res = testdata.fetch(s.url("che.txt"))
            self.assertEqual("che", res.text)

    def test_server_encoding(self):
        name = testdata.get_filename(ext="txt")
        content = testdata.get_unicode_words()

        server = testdata.create_fileserver({
            name: content,
        })
        with server:
            res = testdata.fetch(server.url(name))
            self.assertEqual(environ.ENCODING, res.encoding.upper())
            self.assertEqual(content, res.body)

        server = testdata.create_fileserver({
            name: content,
        }, encoding="UTF-16")
        with server:
            res = testdata.fetch(server.url(name))
            self.assertNotEqual("UTF-8", res.encoding.upper())
            self.assertEqual(content, res.body)


class CookieServerTest(TestCase):
    def test_cookies(self):
        cookies = {
            "foo": testdata.get_ascii(),
            "bar": testdata.get_ascii(),
            "che": 1,
        }

        server = testdata.create_cookieserver(cookies)

        with server:
            res = testdata.fetch(server)
            self.assertEqual(cookies["foo"], res.cookies["foo"])
            self.assertEqual(cookies["bar"], res.cookies["bar"])
            self.assertEqual(str(cookies["che"]), res.cookies["che"])
            self.assertEqual(len(cookies), res.json()["sent_count"])

            res = testdata.fetch(server, cookies=res.cookies)
            self.assertEqual(len(cookies), res.json()["read_count"])

            # test with different case
            res = testdata.fetch(server, headers={"cookie": "foo=1234"})
            self.assertEqual(
                "1234",
                res.json()["unread_cookies"]["foo"]["value"]
            )


class TestDataServerTest(TestCase):
    def test_nested_coroutines_use_one_loop(self):
        async def outer():
            loop = asyncio.get_running_loop()

            async def inner():
                return loop is asyncio.get_running_loop()

            return inner()

        self.assertIs(True, TestDataServer.run_method(outer))

    def test_async_request(self):
        class AsyncServerData(TestData):
            async def get_async_total(self, a, b):
                return {"total": a + b}

        self.addCleanup(TestData.delete_class, AsyncServerData)
        s = Server(TestDataServer(("127.0.0.1", 0)))
        with s:
            url = s.child("get_async_total/2")
            self.assertEqual(
                {"total": 5},
                self.fetch(url, query={"b": 3}).json(),
            )
            self.assertEqual(
                {"total": 6},
                self.fetch(url, body={"b": 4}).json(),
            )

    def test_request(self):
        s = Server(TestDataServer())
        with s:
            res = self.fetch(
                s.child("get_int"),
                query={"min_size": 1, "max_size": 10}
            ).json()
            self.assertTrue(1 <= res <= 10)

            #res = self.fetch(s, query={"foo": 1, "bar": "two"})
            res = self.fetch(s.child("get_int/1/10")).json()
            self.assertTrue(1 <= res <= 10)

            res = self.fetch(
                s.child("get_int"),
                body={"min_size": 1, "max_size": 10}
            ).json()
            self.assertTrue(1 <= res <= 10)


class ServerDataTest(TestCase):
    def test_get_auth_headers(self):
        v = self.get_auth_basic_header_value("foo", "bar")
        self.assertTrue(v.startswith("Basic "))
        self.assertFalse("b'" in v)

        v = self.get_auth_bearer_header_value("foobarche")
        self.assertEqual("Bearer foobarche", v)

        hs = self.get_auth_header(token="chebarfoo")
        self.assertTrue("Authorization" in hs)

        hs = self.get_auth_header(username="bar", password="foo")
        self.assertTrue("Authorization" in hs)

