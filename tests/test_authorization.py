from types import SimpleNamespace

from myteamstat.authorization import is_allowed


def make_update(user_id, chat_type="private"):
    return SimpleNamespace(effective_user=SimpleNamespace(id=user_id),
                           effective_chat=SimpleNamespace(type=chat_type))


def test_owner_is_allowed():
    assert is_allowed(make_update(1), owner_id=1)


def test_stranger_is_blocked():
    assert not is_allowed(make_update(2), owner_id=1)


def test_group_chat_is_blocked():
    assert not is_allowed(make_update(1, "group"), owner_id=1)


def test_everyone_is_blocked_without_owner():
    assert not is_allowed(make_update(1), owner_id=None)
