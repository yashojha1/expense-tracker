from expense_tracker import gmail_client


class FakeHttpError:
    status_code = 403

    def __str__(self):
        return "Quota exceeded for quota metric Total Query Cost; rateLimitExceeded"


class FakeRequest:
    def __init__(self, message_id):
        self.message_id = message_id


class FakeMessages:
    def get(self, **kwargs):
        return FakeRequest(kwargs["id"])


class FakeUsers:
    def messages(self):
        return FakeMessages()


class FakeBatch:
    def __init__(self, service):
        self.service = service
        self.callbacks = []

    def add(self, request, callback, request_id):
        self.callbacks.append((request_id, callback))

    def execute(self):
        self.service.batch_count += 1
        for request_id, callback in self.callbacks:
            if self.service.batch_count == 1:
                callback(request_id, {}, FakeHttpError())
            else:
                callback(request_id, {"snippet": "ok", "internalDate": "1"}, None)


class FakeService:
    def __init__(self):
        self.batch_count = 0

    def users(self):
        return FakeUsers()

    def new_batch_http_request(self):
        return FakeBatch(self)


class TimeoutBatch:
    def __init__(self):
        self.calls = 0

    def add(self, *args, **kwargs):
        pass

    def execute(self):
        self.calls += 1
        raise TimeoutError("Gmail connection timed out")


class TimeoutService:
    def __init__(self):
        self.batch = TimeoutBatch()

    def users(self):
        return FakeUsers()

    def new_batch_http_request(self):
        return self.batch


def test_fetch_messages_retries_quota_failures(monkeypatch):
    waits = []
    monkeypatch.setattr(gmail_client, "_wait_after_quota", waits.append)

    service = FakeService()
    messages, failures = gmail_client.fetch_messages(service, {"m1": "subject"})

    assert service.batch_count == 2
    assert waits == [0]
    assert set(messages) == {"m1"}
    assert failures == []


def test_quota_error_detector_is_specific():
    assert gmail_client._is_quota_rate_limit(FakeHttpError())

    other = type("OtherError", (Exception,), {"status_code": 403})()
    assert not gmail_client._is_quota_rate_limit(other)


def test_incremental_load_marker(tmp_path):
    from expense_tracker.pull import _load_existing_rows

    csv_path = tmp_path / "transactions.csv"
    csv_path.write_text(
        "date,subject_type,amount_inr,counterparty,source,category,message_id,snippet\n"
        "2026-11-26,UPI,100.00,Shop,UPI,Groceries,m1,test\n",
        encoding="utf-8",
    )

    rows, ids = _load_existing_rows(csv_path)

    assert len(rows) == 1
    assert ids == {"m1"}


def test_fetch_messages_retries_connection_timeout(monkeypatch):
    waits = []
    monkeypatch.setattr(gmail_client, "_wait_after_quota", waits.append)

    service = TimeoutService()
    messages, failures = gmail_client.fetch_messages(service, {"m1": "subject"})

    assert messages == {}
    assert len(failures) == 1
    assert service.batch.calls == gmail_client.GMAIL_QUOTA_MAX_RETRIES
    assert waits == [0, 1, 2, 3]
