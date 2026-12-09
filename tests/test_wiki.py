import unittest
from unittest.mock import MagicMock, patch, Mock

import pywikibot
from pywikibot import Page, Site
from pywikibot.data.api import Request

from wiki import Wiki


class TestWiki(unittest.TestCase):

    def setUp(self):
        parameters = [None] * 9
        self._wiki = Wiki(*parameters)
        self._wiki._site = MagicMock(Site)
        self._wiki._config = {"edit_summary": "edit_summary"}

    def test_write_page_exists_show_diff(self):
        page = MagicMock(Page)
        page.exists = MagicMock(return_value=True)
        page.get = MagicMock(return_value="Old text")
        request = MagicMock(Request)
        data = {"parse": {"text": {"*": "New text"}}}
        request.submit = MagicMock(return_value=data)
        self._wiki._site.simple_request = MagicMock(return_value=request)
        pywikibot.diff.cherry_pick = MagicMock()

        self._wiki._write_page(page)

        pywikibot.diff.cherry_pick.assert_called_with("Old text", "New text")

    def test_write_page_merged_text_saved(self):
        page = MagicMock(Page)
        page.exists = MagicMock(return_value=True)
        page.text = "Old text"
        page.get = MagicMock(return_value="Old text")
        self._wiki._site.simple_request = MagicMock()
        merged_text = "Merged text"
        pywikibot.diff.cherry_pick = MagicMock(return_value=merged_text)

        self._wiki._write_page(page)

        self.assertEqual(page.text, merged_text)
        page.save.assert_called()

    @patch("wiki.Page")
    def test_write_year_page_with_extra_parameters(self, MockPage):
        self._wiki._year = "YEAR"
        MockPage.return_value.exists.return_value = False
        self._wiki._add_page_from_template = MagicMock()
        self._wiki._add_projects_year_page = MagicMock()
        self._wiki._add_year_categories = MagicMock()
        self._wiki._create_current_projects_template = MagicMock()
        self._wiki._add_volunteer_tasks_page = MagicMock()
        self._wiki._config["year_pages"] = {
            "simple": {},
            "projects": {"title": "", "template": ""},
            "extra_parameters": [{
                "title": "Page with extra parameters",
                "template": "Template with extra parameters",
                "parameters": {
                    "parameter_1": "value 1",
                    "parameter_2": "value 2"
                }
            }],
            "current_projects_template": "",
            "volunteer_tasks": {"title": ""}
        }

        self._wiki.add_year_pages()

        expected_parameters = {
            "1": "YEAR",
            "parameter_1": "value 1",
            "parameter_2": "value 2"
        }
        self._wiki._add_page_from_template.assert_called_once_with(
            None,
            "Page with extra parameters",
            "Template with extra parameters",
            expected_parameters
        )
