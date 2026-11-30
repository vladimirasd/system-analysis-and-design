# Спецификация требований к агрегатору шавермы

Итерации 1–3 и 5, версия 2.0 от 30 ноября 2026 года. Учтены «Сис анал(1).pdf», пользовательский BPMN из репозитория и последующие замечания. Четвёртая итерация оформляется командой отдельно.

## Что открыть

- [requirements_specification.docx](requirements_specification.docx) — основной редактируемый отчёт для сдачи.
- [requirements_specification.pdf](requirements_specification.pdf) — версия для просмотра с оглавлением и закладками.
- [diagrams_sources.zip](diagrams_sources.zip) — редактируемые диаграммы и неизменённый пользовательский BPMN-исходник.

Word и PDF собраны из одних текстов; номера страниц могут различаться. Диаграммы размещены на альбомных листах A3, остальные страницы — A4. Перед сдачей нужно заполнить ФИО, группу, вуз и преподавателя на титульном листе. Результаты интервью и достижения бизнес-метрик не выдуманы: документ содержит план и целевые значения.

## По этапам

| Этап | Содержание | Текст |
| --- | --- | --- |
| 1 | Карта 19 стейкхолдеров, план выявления, три SMART-цели с ценностью для оператора бизнеса | [01_iteration_1.md](01_iteration_1.md) |
| 2 | Два процесса TO-BE: поиск и выбор; публикация и модерация отзыва | [02_iteration_2.md](02_iteration_2.md) |
| 3 | 15 вариантов использования, три детальных UC по шаблону; 84 действия и 84 связанных FR | [03_iteration_3.md](03_iteration_3.md) |
| 5 | 26 измеримых NFR: общие, веб и десктоп | [05_iteration_5.md](05_iteration_5.md) |

Дополнительно: [видение и правила](00_introduction.md), [чек-лист и глоссарий](06_appendix.md), [полный текст Markdown](requirements_specification.md).

## Диаграммы

- BPMN поиска: [Draw.io](diagrams/02_search_process.drawio), [BPMN 2.0 XML](diagrams/02_search_process.bpmn), [PDF](diagrams/02_search_process.pdf), [PNG](diagrams/02_search_process.png).
- BPMN публикации и модерации: [Draw.io](diagrams/02_review_process.drawio), [BPMN 2.0 XML](diagrams/02_review_process.bpmn), [PDF](diagrams/02_review_process.pdf), [PNG](diagrams/02_review_process.png).
- Use Case: [Draw.io](diagrams/03_use_cases.drawio), [PlantUML](diagrams/03_use_cases.puml), [PDF](diagrams/03_use_cases.pdf), [PNG](diagrams/03_use_cases.png).
- Вход всех пользовательских ролей: [Draw.io](diagrams/03_authentication.drawio), [PlantUML](diagrams/03_authentication.puml), [PDF](diagrams/03_authentication.pdf), [PNG](diagrams/03_authentication.png).

Файлы .drawio открываются в diagrams.net, .bpmn — в редакторе BPMN, .puml — в PlantUML. В каждом сквозном BPMN процессе роли разделены дорожками; карты вынесены в закрытый пул. Развилки и слияния разделены, у каждого процесса одно начало и одно завершение. Технические ошибки описаны в UC и NFR. Выбор источников оценок и поставщика карт пока открыт.

## Воспроизведение сборки

Из корня D:\sad в PowerShell:

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r tools\requirements.txt
.venv\Scripts\python.exe -X utf8 tools\build_diagrams.py
.venv\Scripts\python.exe -X utf8 tools\build_report.py
.venv\Scripts\python.exe -X utf8 tools\validate_deliverables.py
```

Сборка использует Arial из C:\Windows\Fonts. Видение, процессы, NFR и чек-лист редактируются в sources/; сценарии и связанные FR — в tools/revision_content.py; модели процессов — в tools/revision_diagrams.py. Корневые stakeholders.md, requirements_plan.md и business_requirements.md включаются в отчёт. Отчёт проверки структуры — [validation.json](validation.json). Проверка документов не является тестированием реализации приложения.
