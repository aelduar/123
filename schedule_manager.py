#!/usr/bin/env python3
"""Менеджер расписаний для колледжа.

Функции:
- добавление пар (дисциплина, группа, преподаватель, аудитория, время)
- удаление по ID
- просмотр всего расписания
- фильтр по группе и дню недели
- сохранение/загрузка в JSON
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional


WEEKDAYS = {
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
}


@dataclass
class Lesson:
    id: int
    weekday: str
    start_time: str
    end_time: str
    subject: str
    teacher: str
    group: str
    room: str

    def validate(self) -> None:
        wd = self.weekday.lower().strip()
        if wd not in WEEKDAYS:
            raise ValueError(
                f"Некорректный день недели: {self.weekday}. Используйте: {', '.join(sorted(WEEKDAYS))}"
            )

        for value, label in ((self.start_time, "start_time"), (self.end_time, "end_time")):
            try:
                datetime.strptime(value, "%H:%M")
            except ValueError as exc:
                raise ValueError(f"Некорректный формат {label}: {value}. Ожидается HH:MM") from exc

        if self.start_time >= self.end_time:
            raise ValueError("Время начала должно быть раньше времени окончания")

        for required, label in (
            (self.subject, "subject"),
            (self.teacher, "teacher"),
            (self.group, "group"),
            (self.room, "room"),
        ):
            if not required.strip():
                raise ValueError(f"Поле {label} не должно быть пустым")


class ScheduleManager:
    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.lessons: List[Lesson] = []
        self._next_id = 1

    def load(self) -> None:
        if not self.storage_path.exists():
            self.lessons = []
            self._next_id = 1
            return

        data = json.loads(self.storage_path.read_text(encoding="utf-8"))
        self.lessons = [Lesson(**item) for item in data]
        for lesson in self.lessons:
            lesson.validate()
        self._next_id = max((lesson.id for lesson in self.lessons), default=0) + 1

    def save(self) -> None:
        payload = [asdict(lesson) for lesson in self.lessons]
        self.storage_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add_lesson(
        self,
        weekday: str,
        start_time: str,
        end_time: str,
        subject: str,
        teacher: str,
        group: str,
        room: str,
    ) -> Lesson:
        lesson = Lesson(
            id=self._next_id,
            weekday=weekday.lower().strip(),
            start_time=start_time,
            end_time=end_time,
            subject=subject.strip(),
            teacher=teacher.strip(),
            group=group.strip(),
            room=room.strip(),
        )
        lesson.validate()

        self._ensure_no_conflicts(lesson)
        self.lessons.append(lesson)
        self._next_id += 1
        self._sort()
        self.save()
        return lesson

    def remove_lesson(self, lesson_id: int) -> bool:
        initial_count = len(self.lessons)
        self.lessons = [lesson for lesson in self.lessons if lesson.id != lesson_id]
        removed = len(self.lessons) < initial_count
        if removed:
            self.save()
        return removed

    def list_lessons(
        self,
        group: Optional[str] = None,
        weekday: Optional[str] = None,
    ) -> List[Lesson]:
        result: Iterable[Lesson] = self.lessons
        if group:
            group_norm = group.strip().lower()
            result = (lesson for lesson in result if lesson.group.lower() == group_norm)
        if weekday:
            day_norm = weekday.strip().lower()
            result = (lesson for lesson in result if lesson.weekday == day_norm)
        return sorted(result, key=lambda x: (x.weekday, x.start_time, x.group, x.room))

    def _sort(self) -> None:
        order = {day: idx for idx, day in enumerate(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday"])}
        self.lessons.sort(key=lambda x: (order.get(x.weekday, 100), x.start_time, x.group, x.room))

    @staticmethod
    def _to_minutes(value: str) -> int:
        hour, minute = value.split(":")
        return int(hour) * 60 + int(minute)

    def _ensure_no_conflicts(self, lesson: Lesson) -> None:
        new_start = self._to_minutes(lesson.start_time)
        new_end = self._to_minutes(lesson.end_time)

        for existing in self.lessons:
            if existing.weekday != lesson.weekday:
                continue

            existing_start = self._to_minutes(existing.start_time)
            existing_end = self._to_minutes(existing.end_time)
            overlaps = new_start < existing_end and existing_start < new_end
            if not overlaps:
                continue

            if existing.group.lower() == lesson.group.lower():
                raise ValueError(
                    f"Конфликт по группе {lesson.group}: пересекается с занятием ID {existing.id}"
                )
            if existing.teacher.lower() == lesson.teacher.lower():
                raise ValueError(
                    f"Конфликт по преподавателю {lesson.teacher}: пересекается с занятием ID {existing.id}"
                )
            if existing.room.lower() == lesson.room.lower():
                raise ValueError(
                    f"Конфликт по аудитории {lesson.room}: пересекается с занятием ID {existing.id}"
                )


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Менеджер расписаний колледжа")
    parser.add_argument("--file", default="schedule.json", help="Путь к JSON файлу расписания")

    sub = parser.add_subparsers(dest="command", required=True)

    add_cmd = sub.add_parser("add", help="Добавить занятие")
    add_cmd.add_argument("--weekday", required=True, help="День недели (monday..saturday)")
    add_cmd.add_argument("--start", required=True, help="Время начала HH:MM")
    add_cmd.add_argument("--end", required=True, help="Время окончания HH:MM")
    add_cmd.add_argument("--subject", required=True, help="Предмет")
    add_cmd.add_argument("--teacher", required=True, help="Преподаватель")
    add_cmd.add_argument("--group", required=True, help="Группа")
    add_cmd.add_argument("--room", required=True, help="Аудитория")

    list_cmd = sub.add_parser("list", help="Показать занятия")
    list_cmd.add_argument("--group", help="Фильтр по группе")
    list_cmd.add_argument("--weekday", help="Фильтр по дню недели")

    remove_cmd = sub.add_parser("remove", help="Удалить занятие")
    remove_cmd.add_argument("--id", type=int, required=True, help="ID занятия")

    return parser


def format_lessons(lessons: List[Lesson]) -> str:
    if not lessons:
        return "Расписание пусто"
    lines = []
    for lesson in lessons:
        lines.append(
            f"[{lesson.id}] {lesson.weekday:9} {lesson.start_time}-{lesson.end_time} | "
            f"{lesson.group:10} | {lesson.subject:20} | {lesson.teacher:20} | ауд. {lesson.room}"
        )
    return "\n".join(lines)


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()

    manager = ScheduleManager(Path(args.file))
    manager.load()

    try:
        if args.command == "add":
            lesson = manager.add_lesson(
                weekday=args.weekday,
                start_time=args.start,
                end_time=args.end,
                subject=args.subject,
                teacher=args.teacher,
                group=args.group,
                room=args.room,
            )
            print(f"Занятие добавлено. ID={lesson.id}")
            return 0

        if args.command == "list":
            print(format_lessons(manager.list_lessons(group=args.group, weekday=args.weekday)))
            return 0

        if args.command == "remove":
            removed = manager.remove_lesson(args.id)
            if not removed:
                print(f"Занятие с ID={args.id} не найдено")
                return 1
            print("Занятие удалено")
            return 0
    except ValueError as exc:
        print(f"Ошибка: {exc}")
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
