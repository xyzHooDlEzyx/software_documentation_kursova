from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Iterable

from .models import AchievementCode


@dataclass(frozen=True)
class AchievementFacts:
    session_count: int
    total_duration_min: Decimal
    cardio_distance_km: Decimal
    maximum_strength_load_kg: Decimal | None


class AchievementRule(ABC):
    """Chain handler: test one achievement and forward the facts."""

    def __init__(self) -> None:
        self._next: AchievementRule | None = None

    def set_next(self, rule: "AchievementRule") -> "AchievementRule":
        self._next = rule
        return rule

    def handle(
        self,
        facts: AchievementFacts,
        earned: set[AchievementCode],
        unlocked: set[AchievementCode],
    ) -> set[AchievementCode]:
        if self.code not in earned and self.matches(facts):
            unlocked.add(self.code)
        if self._next is not None:
            return self._next.handle(facts, earned, unlocked)
        return unlocked

    @property
    @abstractmethod
    def code(self) -> AchievementCode:
        raise NotImplementedError

    @abstractmethod
    def matches(self, facts: AchievementFacts) -> bool:
        raise NotImplementedError


class FirstWorkoutRule(AchievementRule):
    """Chain handler: unlock the first-workout achievement."""

    @property
    def code(self) -> AchievementCode:
        return AchievementCode.FIRST_WORKOUT

    def matches(self, facts: AchievementFacts) -> bool:
        return facts.session_count >= 1


class FiveWorkoutsRule(AchievementRule):
    """Chain handler: unlock the five-workouts achievement."""

    @property
    def code(self) -> AchievementCode:
        return AchievementCode.FIVE_WORKOUTS

    def matches(self, facts: AchievementFacts) -> bool:
        return facts.session_count >= 5


class HundredMinutesRule(AchievementRule):
    """Chain handler: unlock the hundred-minutes achievement."""

    @property
    def code(self) -> AchievementCode:
        return AchievementCode.ONE_HUNDRED_MINUTES

    def matches(self, facts: AchievementFacts) -> bool:
        return facts.total_duration_min >= Decimal("100")


class MarathonerRule(AchievementRule):
    """Chain handler: unlock the marathon-distance achievement."""

    @property
    def code(self) -> AchievementCode:
        return AchievementCode.MARATHONER

    def matches(self, facts: AchievementFacts) -> bool:
        return facts.cardio_distance_km >= Decimal("42.2")


class HeavyweightRule(AchievementRule):
    """Chain handler: unlock the heavyweight achievement."""

    @property
    def code(self) -> AchievementCode:
        return AchievementCode.HEAVYWEIGHT

    def matches(self, facts: AchievementFacts) -> bool:
        return (
            facts.maximum_strength_load_kg is not None
            and facts.maximum_strength_load_kg >= Decimal("100")
        )


def build_achievement_chain() -> AchievementRule:
    """Build the Chain of Responsibility in deterministic order."""
    head = FirstWorkoutRule()
    head.set_next(FiveWorkoutsRule()).set_next(HundredMinutesRule()).set_next(
        MarathonerRule()
    ).set_next(HeavyweightRule())
    return head


class AchievementEvaluator:
    @staticmethod
    def evaluate(
        facts: AchievementFacts, already_earned: Iterable[str] = ()
    ) -> set[AchievementCode]:
        earned = {AchievementCode(code) for code in already_earned}
        return build_achievement_chain().handle(facts, earned, set())


@dataclass(frozen=True)
class ChallengeFact:
    completed_at: datetime
    duration_min: Decimal


@dataclass(frozen=True)
class ChallengeProgress:
    progress_value: Decimal
    completed: bool
    expired: bool


class ChallengeProgressEvaluator:
    @staticmethod
    def evaluate(
        *,
        goal_kind: str,
        goal_value: int,
        joined_at: datetime,
        start_at: datetime,
        end_at: datetime,
        facts: Iterable[ChallengeFact],
        now: datetime,
        already_completed: bool = False,
    ) -> ChallengeProgress:
        eligible = [
            fact
            for fact in facts
            if fact.completed_at > joined_at
            and fact.completed_at >= start_at
            and fact.completed_at < end_at
        ]
        if goal_kind == "workouts":
            value = Decimal(len(eligible))
        elif goal_kind == "minutes":
            value = sum((fact.duration_min for fact in eligible), Decimal("0"))
        else:
            raise ValueError("Unsupported challenge goal kind.")
        completed = already_completed or value >= Decimal(goal_value)
        return ChallengeProgress(
            progress_value=value,
            completed=completed,
            expired=not completed and now >= end_at,
        )
