# Менеджер расписаний для колледжа

CLI-приложение на Python для ведения учебного расписания.

## Возможности
- Добавление занятий.
- Проверка конфликтов (группа, преподаватель, аудитория).
- Просмотр общего расписания.
- Фильтрация по группе и дню недели.
- Удаление занятия по ID.
- Сохранение в JSON.

## Запуск
```bash
python3 schedule_manager.py --file schedule.json add \
  --weekday monday --start 09:00 --end 10:30 \
  --subject "Математика" --teacher "Иванов" --group "ИС-21" --room "101"

python3 schedule_manager.py --file schedule.json list
python3 schedule_manager.py --file schedule.json list --weekday monday
python3 schedule_manager.py --file schedule.json remove --id 1
```

## Тесты
```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```
