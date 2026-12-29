import logging
from datetime import datetime
from types import SimpleNamespace

import pytest
from pytest_mock import MockerFixture

MODULE = "dags.ro_dou_src.dou_dag_generator"


@pytest.fixture
def specs():
    return SimpleNamespace(callback=None)


@pytest.fixture
def notifier(mocker: MockerFixture):
    mocker.patch(f"{MODULE}.Variable.get", return_value=None)
    return mocker.patch(f"{MODULE}.SlackWebhookNotifier")


def _build_context(exception):
    return {
        "task_instance": SimpleNamespace(
            task_id="send_notification",
            state="failed",
            log_url="http://airflow/log",
        ),
        "dag_run": SimpleNamespace(
            dag_id="my_dag", execution_date=datetime(2026, 12, 29, 5, 0)
        ),
        "exception": exception,
    }


def test_failure_is_sent_through_the_webhook_connection(dag_gen, specs, notifier):
    context = _build_context(ValueError("boom"))

    dag_gen._notify_on_failure(specs, context)

    kwargs = notifier.call_args.kwargs
    assert kwargs["slack_webhook_conn_id"] == "slack_notify_rodou_dagrun"
    assert "my_dag" in kwargs["text"]
    assert "send_notification" in kwargs["text"]
    assert "boom" in kwargs["text"]
    notifier.return_value.notify.assert_called_once_with(context)


def test_long_exception_is_truncated(dag_gen, specs, notifier):
    dag_gen._notify_on_failure(specs, _build_context(ValueError("x" * 50_000)))

    text = notifier.call_args.kwargs["text"]
    assert len(text) < 2_000
    assert "Ver log completo" in text


def test_webhook_url_in_exception_is_masked(dag_gen, specs, notifier):
    url = "https://hooks.slack.com/services/T000/B000/secret"

    dag_gen._notify_on_failure(
        specs, _build_context(ValueError(f"400 Client Error for url: {url}"))
    )

    text = notifier.call_args.kwargs["text"]
    assert "secret" not in text
    assert "400 Client Error" in text


def test_slack_error_is_logged_and_not_raised(dag_gen, specs, notifier, caplog):
    notifier.return_value.notify.side_effect = RuntimeError("slack is down")

    with caplog.at_level(logging.ERROR):
        dag_gen._notify_on_failure(specs, _build_context(ValueError("boom")))

    assert "slack is down" in caplog.text
