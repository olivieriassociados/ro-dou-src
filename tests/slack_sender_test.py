import logging
from collections import namedtuple

import pytest
import requests
from dags.ro_dou_src.notification.slack_sender import SlackSender
from pytest_mock import MockerFixture

WEBHOOK = "https://some-url.com/xxx"
REQUESTS_POST = "dags.ro_dou_src.notification.slack_sender.requests.post"


@pytest.fixture
def mocked_specs():
    Specs = namedtuple(
        "Specs",
        [
            "slack",
            "hide_filters",
            "header_text",
            "footer_text",
            "no_results_found_text",
        ],
    )
    return Specs(
        {"webhook": WEBHOOK},
        False,
        None,
        None,
        "Nenhum dos termos pesquisados foi encontrado nesta consulta.",
    )


def _build_report(title):
    return [
        {
            "result": {
                "single_group": {
                    "cultura": {
                        "single_department": [
                            {
                                "section": "DOU - Seção 3",
                                "title": title,
                                "href": "http://some-link.com",
                                "abstract": "Programa de <%%>cultura</%%> local",
                                "date": "28/12/2026",
                            }
                        ]
                    }
                }
            },
            "header": None,
        }
    ]


def _build_response(status_code, body):
    response = requests.Response()
    response.status_code = status_code
    response._content = body.encode("utf-8")
    response.url = WEBHOOK
    return response


@pytest.mark.parametrize(
    "title, expected",
    [
        (None, "Sem título"),
        ("", "Sem título"),
        ("   ", "Sem título"),
        ("PORTARIA Nº 1", "PORTARIA Nº 1"),
    ],
)
def test_send_report_never_sends_empty_title(
    mocker: MockerFixture, mocked_specs, title, expected
):
    post = mocker.patch(REQUESTS_POST, return_value=_build_response(200, "ok"))

    SlackSender(mocked_specs).send_report(_build_report(title))

    blocks = post.call_args.kwargs["json"]["blocks"]
    # blocks[0] is the "Termo: cultura" header
    assert blocks[1]["text"]["text"] == expected
    assert blocks[2]["text"]["text"] == "Programa de *cultura* local"


def test_flush_logs_slack_response_body_and_raises_on_error(
    mocker: MockerFixture, mocked_specs, caplog
):
    mocker.patch(REQUESTS_POST, return_value=_build_response(400, "invalid_blocks"))

    with caplog.at_level(logging.ERROR), pytest.raises(requests.HTTPError):
        SlackSender(mocked_specs).send_report(_build_report("PORTARIA Nº 1"))

    assert "400" in caplog.text
    assert "invalid_blocks" in caplog.text
    assert WEBHOOK not in caplog.text
