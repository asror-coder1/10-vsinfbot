from app.modules.admin.authorization import role_allows


def test_super_admin_allows_all_sensitive_actions():
    assert role_allows("super_admin", "delete_quiz") is True
    assert role_allows("super_admin", "settings") is True


def test_admin_can_adjust_coins_but_moderator_cannot():
    assert role_allows("admin", "coin_adjustment") is True
    assert role_allows("moderator", "coin_adjustment") is False


def test_moderator_can_create_quiz_but_not_delete():
    assert role_allows("moderator", "create_quiz") is True
    assert role_allows("moderator", "delete_quiz") is False


def test_unknown_role_has_no_permissions():
    assert role_allows(None, "view_dashboard") is False
