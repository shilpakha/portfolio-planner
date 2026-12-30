import pytest
from django.contrib.auth import get_user_model

import demo_data
from portfolio.models import Goal, Holding, RecommendationPlan, Transaction

User = get_user_model()


def test_demo_clients_can_be_added_once_and_removed(db):
    other = User.objects.create_user("real", password="x")
    Holding.objects.create(client=other, symbol="ABC", name="Abc", asset_class="equity", units=1, avg_cost=1)
    demo_data.add()
    assert User.objects.count() == 4 and Holding.objects.count() == 13
    assert Holding.objects.get(symbol="RELIANCE").units == 60
    assert not any(user.has_usable_password() for user in User.objects.filter(username__startswith="demo_"))
    with pytest.raises(SystemExit):
        demo_data.add()
    assert Holding.objects.count() == 13

    assert demo_data.remove() == 3
    assert list(User.objects.all()) == [other] and Holding.objects.get().client == other
    assert not (Transaction.objects.exists() or Goal.objects.exists() or RecommendationPlan.objects.exists())


def test_a_real_account_with_a_demo_name_is_left_alone(db):
    User.objects.create_user("demo_priya", password="x")
    for change in (demo_data.add, demo_data.remove):
        with pytest.raises(SystemExit):
            change()
    assert User.objects.count() == 1
