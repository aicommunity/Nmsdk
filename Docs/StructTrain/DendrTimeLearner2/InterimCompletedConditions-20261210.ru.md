# Завершённые условия новой серии: промежуточный срез

В таблице приведены только завершённые и сохранённые результаты. Завершение условия не означает достижения сходимости. Частотный контроль 20000 Гц на M40 и последний ресурсный пилот ещё выполняются и в таблицу не включены.

| Условие | Гц | Предъявления Train, включая финальные проверки | Исход | Cal |
|---|---:|---:|---|---|
| dtl2_branch_span480_c1000pf_ns_canonical_b2048_f | 2000 | 816 | invalid_observation | nonseparable |
| dtl2_branch_span480_c1000pf_rs_canonical_b2048_f | 2000 | 1476 | invalid_observation | nonseparable |
| dtl2_branch_span480_c25pf_ns_canonical_b2048_f | 20000 | 174 | budget_exhausted | nonseparable |
| dtl2_classic_span25_c1000pf_ns_canonical_b128_b | 2000 | 6 | invalid_observation | nonseparable |
| dtl2_classic_span480_c1000pf_ns_canonical_b2048_f | 2000 | 312 | invalid_observation | nonseparable |
| dtl2_classic_span480_c1000pf_rs_canonical_b2048_f | 2000 | 192 | invalid_observation | nonseparable |
| dtl2_classic_span480_c25pf_ns_canonical_b2048_f | 20000 | 121 | budget_exhausted | nonseparable |
| dtl2_classic_span480_c25pf_rs_canonical_b2048_f | 20000 | 133 | budget_exhausted | nonseparable |

Для всех восьми сохранённых условий положительное выполнение критерия сходимости не установлено. Все восемь Cal завершились без разделяющего порога. Эти результаты не доказывают несходимость алгоритма в общем случае и не отменяют исторические 8/8 при 250 пФ. Нельзя переносить выводы семи опытов на 480 мс и одного на 25 мс на ещё не выполненные серии 50/100/200 мс.

Точные ссылки на исходные результаты приведены в InterimCompletedConditions-20261210.json. Test не запускался; выбор критерия по Test не выполнялся.
