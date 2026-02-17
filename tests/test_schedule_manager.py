import tempfile
import unittest
from pathlib import Path

from schedule_manager import ScheduleManager


class ScheduleManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.storage = Path(self.tmpdir.name) / "schedule.json"
        self.manager = ScheduleManager(self.storage)
        self.manager.load()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_add_and_filter(self):
        self.manager.add_lesson(
            weekday="monday",
            start_time="09:00",
            end_time="10:30",
            subject="Математика",
            teacher="Иванов",
            group="ИС-21",
            room="101",
        )
        self.manager.add_lesson(
            weekday="tuesday",
            start_time="10:40",
            end_time="12:10",
            subject="Физика",
            teacher="Петров",
            group="ИС-22",
            room="102",
        )

        monday = self.manager.list_lessons(weekday="monday")
        self.assertEqual(len(monday), 1)
        self.assertEqual(monday[0].subject, "Математика")

        group = self.manager.list_lessons(group="ИС-22")
        self.assertEqual(len(group), 1)
        self.assertEqual(group[0].teacher, "Петров")

    def test_conflict_by_group(self):
        self.manager.add_lesson(
            weekday="wednesday",
            start_time="11:00",
            end_time="12:30",
            subject="Информатика",
            teacher="Сидоров",
            group="П-11",
            room="205",
        )

        with self.assertRaises(ValueError):
            self.manager.add_lesson(
                weekday="wednesday",
                start_time="12:00",
                end_time="13:00",
                subject="История",
                teacher="Смирнов",
                group="П-11",
                room="206",
            )

    def test_persistence(self):
        self.manager.add_lesson(
            weekday="thursday",
            start_time="08:00",
            end_time="09:30",
            subject="Химия",
            teacher="Орлов",
            group="Б-31",
            room="301",
        )

        other = ScheduleManager(self.storage)
        other.load()
        lessons = other.list_lessons()
        self.assertEqual(len(lessons), 1)
        self.assertEqual(lessons[0].subject, "Химия")


if __name__ == "__main__":
    unittest.main()
