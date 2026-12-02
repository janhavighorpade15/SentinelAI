from __future__ import annotations

from app.rules.models import RuleConfig


class RuleManager:
    def __init__(self, rules: dict[str, RuleConfig] | None = None) -> None:
        self.rules = rules or self._default_rules()

    def is_enabled(self, rule_name: str) -> bool:
        config = self.rules.get(rule_name)
        return config.enabled if config is not None else False

    def params(self, rule_name: str) -> dict:
        config = self.rules.get(rule_name)
        return config.params if config is not None else {}

    def set_rule_enabled(self, rule_name: str, enabled: bool) -> None:
        config = self.rules.get(rule_name)
        if config is None:
            self.rules[rule_name] = RuleConfig(name=rule_name, enabled=enabled)
            return
        config.enabled = enabled

    def set_rule_params(self, rule_name: str, params: dict) -> None:
        config = self.rules.get(rule_name)
        if config is None:
            self.rules[rule_name] = RuleConfig(name=rule_name, enabled=True, params=dict(params))
            return
        config.params = dict(params)

    @staticmethod
    def _default_rules() -> dict[str, RuleConfig]:
        return {
            "person_enters_zone": RuleConfig(name="person_enters_zone", enabled=True),
            "person_exits_zone": RuleConfig(name="person_exits_zone", enabled=True),
            "person_inside_zone": RuleConfig(name="person_inside_zone", enabled=True),
            "person_stays_longer_than": RuleConfig(
                name="person_stays_longer_than",
                enabled=True,
                params={"threshold_seconds": 10.0, "cooldown_seconds": 5.0},
            ),
            "maximum_occupancy": RuleConfig(name="maximum_occupancy", enabled=True, params={"limit": 10}),
            "minimum_occupancy": RuleConfig(name="minimum_occupancy", enabled=True, params={"minimum": 0}),
        }
