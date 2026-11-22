"""Ownership and destructive project operations use isolated storage only."""
from copy import deepcopy

import pytest

from eir import access, teams
from eir.filestore import LocalFileStore, MemoryFileStore
from eir.migrate import CURRENT, upgrade
from eir.repository import InMemoryRepository, JsonFileRepository
from eir.seed import demo_ventures
from eir.serde import from_dict, to_dict
from eir.models import Venture


@pytest.fixture(params=["memory", "disk"])
def storage(request, tmp_path):
    if request.param == "disk":
        return JsonFileRepository(tmp_path / "records"), LocalFileStore(tmp_path / "files")
    return InMemoryRepository([]), MemoryFileStore()


def test_explicit_owner_and_legacy_migration():
    old = deepcopy(demo_ventures()[0])
    old.owner_account_id, old.schema = "", 2
    expected = old.members[0].account
    upgrade(old)
    assert old.owner_account_id == expected and old.schema == CURRENT
    old.members.reverse()
    upgrade(old)
    assert old.owner_account_id == expected
    assert from_dict(Venture, to_dict(old)).owner_account_id == expected
    old.schema, old.owner_account_id = 2, ""
    old.members[0].account = ""
    upgrade(old)
    assert old.owner_account_id == ""  # do not grant a different member ownership


def test_permissions_confirmation_cleanup_and_stale_saves(storage):
    repo, files = storage
    owner, member = access.Account("owner", "Owner"), access.Account("member", "Member")
    v = teams.create_workspace(repo, owner, "Delete me", "Description")
    teams.join_venture(v, member)
    repo.save(v)
    other = teams.create_workspace(repo, owner, "Keep me", "")
    files.put(f"{v.id}/document/v1.pdf", b"first")
    files.put(f"{v.id}/document/v1.pdf.txt", b"extracted")
    files.put(f"{v.id}/orphan/v2.pdf", b"orphan")
    files.put(f"{other.id}/keep.txt", b"keep")
    assert access.is_owner(owner, v) and not access.is_owner(member, v)
    for actor in (member, access.Account("outsider", "Outsider"),
                  access.Account(owner.id, "Staff", access.Role.STAFF)):
        with pytest.raises(PermissionError):
            teams.delete_workspace(repo, files, actor, v.id, v.name)
    with pytest.raises(ValueError):
        teams.delete_workspace(repo, files, owner, v.id, "wrong")
    assert files.get(f"{v.id}/document/v1.pdf") == b"first"
    stale = deepcopy(v)
    teams.delete_workspace(repo, files, owner, v.id, v.name)
    with pytest.raises(KeyError):
        repo.get(v.id)
    with pytest.raises(KeyError):
        repo.save(stale)
    for key in ("document/v1.pdf", "document/v1.pdf.txt", "orphan/v2.pdf"):
        with pytest.raises(KeyError):
            files.get(f"{v.id}/{key}")
    assert files.get(f"{other.id}/keep.txt") == b"keep"
    assert repo.get(other.id).name == "Keep me"
    assert teams.find_invited_venture(repo, teams.invitation_code(v)) is None


def test_cleanup_failure_keeps_project_for_retry(storage, monkeypatch):
    repo, files = storage
    owner = access.Account("owner", "Owner")
    v = teams.create_workspace(repo, owner, "Retry", "")
    def fail(_):
        raise OSError("disk unavailable")
    monkeypatch.setattr(files, "delete_project", fail)
    with pytest.raises(OSError):
        teams.delete_workspace(repo, files, owner, v.id, v.name)
    assert repo.get(v.id).name == "Retry"


def test_deleted_disk_projects_do_not_reseed_or_reappear(tmp_path):
    repo = JsonFileRepository(tmp_path)
    repo.initialize(demo_ventures())
    records = repo.list()
    for v in records:
        repo.delete(v.id)
    reopened = JsonFileRepository(tmp_path)
    reopened.initialize(demo_ventures())
    assert reopened.list() == []
    with pytest.raises(KeyError):
        reopened.save(records[0])


def test_file_cleanup_rejects_escape_and_preserves_seed(tmp_path):
    store = LocalFileStore(tmp_path / "files")
    outside = tmp_path / "keep.txt"
    outside.write_text("keep")
    for bad in ("", "..", "../", "/tmp", "a/../b"):
        with pytest.raises((KeyError, ValueError)):
            store.delete_project(bad)
    assert outside.read_text() == "keep"
