import unittest
from unittest.mock import MagicMock, patch

import pywikibot

from phab import Phab


class TestPhab(unittest.TestCase):
    def setUp(self):
        config = {
            "phab": {
                "parent_project_id": 1,
                "request_delay": 0,
                "api_url": "http://site.url"
            },
            "wiki": {
                "project_namespace": "Project"
            }
        }
        self._phab = Phab(config, False)
        pywikibot.config.family = "wikimediachapter"
        pywikibot.config.mylang = "se"

    @patch("phab.requests")
    def test_add_project(self, mock_requests):
        mock_requests.post.side_effect = MockApi().post
        name_en = "Project in English"
        name_sv = "Projekt på svenska"
        description = "Description of the project."

        result = self._phab.add_project(name_en, name_sv, description)

        request_calls = mock_requests.post.mock_calls
        assert request_calls[2].args[0] == "http://site.url/project.edit"
        edit_arguments = request_calls[2].args[1]
        assert edit_arguments.get("transactions[0][type]") == "name"
        assert edit_arguments.get(
            "transactions[0][value]") == "Parent-Project-in-English"
        assert edit_arguments.get("transactions[1][type]") == "slugs"
        assert edit_arguments.get(
            "transactions[1][value][0]") == "Parent-Projekt-på-svenska"
        assert edit_arguments.get("transactions[2][type]") == "description"
        assert edit_arguments.get(
            "transactions[2][value]") == "//[[//se.wikimedia.org/wiki/Project:Projekt på svenska | More project information (in Swedish)]]//\n\nDescription of the project."  # noqa: E501
        assert edit_arguments.get("transactions[3][type]") == "parent"
        assert edit_arguments.get(
            "transactions[3][value]") == "PHID-PROJ-abc123"
        assert result == (2, "Parent-Project-in-English")

    @patch("phab.requests")
    def test_add_project_with_previous_year(self, mock_requests):
        api = MockApi()
        api.existing_project = "Parent-Project-in-English-2025"
        mock_requests.post.side_effect = api.post
        name_en = "Project in English 2026"
        name_sv = "Projekt på svenska 2026"
        description = "Description of the project."

        self._phab.add_project(name_en, name_sv, description)

        request_calls = mock_requests.post.mock_calls
        edit_arguments = request_calls[3].args[1]
        assert edit_arguments.get("transactions[0][type]") == "name"
        assert edit_arguments.get(
            "transactions[0][value]") == "Parent-Project-in-English-2026"
        assert edit_arguments.get("transactions[1][type]") == "slugs"
        assert edit_arguments.get(
            "transactions[1][value][0]") == "Parent-Projekt-på-svenska-2026"
        description = """<< #Parent-Project-in-English-2025
//[[//se.wikimedia.org/wiki/Project:Projekt på svenska 2026 | More project information (in Swedish)]]//

Description of the project."""  # noqa: E501
        assert edit_arguments.get("transactions[2][value]") == description


class MockApi:
    """Mocks handling requests and sending responses.

    Attributes
    ----------
    self.existing_project : str | None
        Name of a project that already exists. If 'constraints[query]' match
          this the response will contain the project.
    """

    def __init__(self):
        self.existing_project: str | None = None

    def post(self, url, data, headers):
        if url.endswith("/project.search"):
            if data.get("constraints[ids][0]") == 1:
                parent_project_data = {
                    "id": 1,
                    "phid": "PHID-PROJ-abc123",
                    "fields": {
                        "name": "Parent"
                    }
                }
                return self._make_mock_response(parent_project_data)

            if (
                self.existing_project is not None
                and data.get("constraints[query]") == self.existing_project
            ):
                project_data = {
                    "id": 3,
                    "phid": "PHID-PROJ-efg456",
                    "fields": {
                        "name": self.existing_project
                    }
                }
                return self._make_mock_response(project_data)

            return self._make_mock_response()

        if url.endswith("/project.edit"):
            result_object = {"id": 2}
            return self._make_mock_response(result_object=result_object)

    def _make_mock_response(self, result_data=None, result_object=None):
        """Create a mock response.

        Parameters
        ----------
        result_data : dict, optional
            `result.data` in the response will be a list containing this. Empty
            list if not given.
        result_object : dict, optional
            `result.object` the response. Empty dict if not given.

        Returns
        -------
        MagicMock
            Mocked response containing the data given in the parameters. Also
            contains other parameters that are required.

        """
        data = [result_data] if result_data else []
        object_ = result_object if result_object else {}
        response_data = {
            "error_info": "",
            "result": {
                "data": data,
                "object": object_
            }
        }
        response = MagicMock()
        response.json.return_value = response_data
        return response
