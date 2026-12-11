# Interleaved managed: физическое чтение окон /636–638

Просмотр сохранённых инженерных C++ fixtures показал: прежний Interleaved
Plan использует M=2, ISI .01/.08 или .01/.07 и budget6, в отличие от нового
M4/20кГц/budget128. Нельзя переименовать эти данные и выдать их за текущую
научную пару R2. Подходящий полный M4 interleaved TrainCal не подтверждён.

## Реализованный участок

PhysicalTrainStream получил явный schedule_profile. По умолчанию остаются
current_complete_sessions_v1, проверка полного последовательного порядка
и прежний отказ safe_step_round_robin. Новый managed-only профиль
current_interleaved_managed_v1 требует именно соответствующее расписание.
Локальные методы и неизвестные profiles отвергаются. Живые frozen contexts
607/629/630/633 и их исходники не обновлялись.

Новый InterleavedManagedPhysicalStream использует те же полные проверки
каждого dense scalar, временной сетки, source/terminal events, собственного
receiver image и всех незатронутых параметров дерева. Убирается только
неверный для interleaving запрет возвращаться к предыдущему получателю.
Изменять чужие частные листья, общий ствол или фиксированный reference
по-прежнему запрещает TreeHistory. Сохраняется compact global timeline
ревизий, собственных epochs и фактических задержек для будущего peer audit.

read_interleaved_primary читает весь ordered Train inventory и сопоставляет
его с валидатором635, не удерживая в памяти все JSON model images.
Его complete относится только к физическим окнам и schedule journal.
Peer revision semantics, managed transactions/certificates и joint/Cal/export
пока явно false; scientific_TrainCal_accepted=false. read_parent не выдаёт
полную interleaved приёмку и не вызывает sequential journal verifier с
произвольно обнулёнными peer_transitions.

## Квалификация на .15

636 завершился до численного чтения: Git отсутствовал в PATH SSHсеанса.
Job84a445bc-df1c-4362-bcbf-53f664255fbc, creation134414886862489259 /
exit134414886864539537, code1/allclosed/noforce.
637 проверял этот закрытый отказ и также завершился до численного чтения:
исходный stderr содержит локализованные системные байты, не UTF8.
Job58dacd94-4812-44aa-ae1c-f959f3026903, creation134414887871723464 /
exit134414887873510825, code1/allclosed/noforce. Их source/receipts сохранены.
638 использует фактический установленный VS Git только в собственном PATH,
ASCII markers читает как bytes, проверяет оба предыдущих закрытия и
отсутствие их numeric outputs. Повторов Native/обучения не было.

Source638 Root3001bd473 /Bin575ffde16,8source files,
finite packs65986/25163B проверены до доставки. Bounded Job
Local\AxoneWorker-88ed0763-ff45-43c2-865e-99523847d8ff,
creation134414888744125865/exit134414888872226102,
2GiB/16/1800с, natural0/valid/allclosed/noforce за12.826с.

Взято настоящее train0 уже принятого200мс parent562, без его повторного
вычисления. Проверены exact accepted564 proof, frozen607 proof/owner,
Git-qualified context loader630 и source closure SDK до/после.
Старый607 и новый reader на одних исходных данных независимо прочитали
30001отсчёт/450015scalars; совпали все результаты dense checks, captures,
receiver images, tree values/images, последовательность и terminal packets.
Это регрессия общего R1физического reader, НЕ доказательство R2interleaving.
Все18test methods также прошли:13schedule635 и5явных profile/projection
контролей. Synthetic fixtures не являются научными Native результатами.

CSV projections оставлены на .15E Reviews/
p8-interleaved-physical638-regression-01; в Git не копируются.
38compact raw receipts всех636/637/638 и inventory/attrs сохранены
на .15E Reviews/p8-interleaved-physical638-qualification-01 и Root/Bin
Attempts/p8-physical636638. Известные технические отказы не скрыты.

## Что остаётся

Полный managed peer-revision audit должен пересчитать смену общей tree
identity из первичных образов, проверить сохранение собственных epochs,
references/certificates и все R-1 принятия каждого шага. Затем нужны
managed journal residuals/фактические delay edits, полные joint/Cal/export,
квалифицированный отдельный frozen context и реальные исходные R2seq/
roundrobin условия488 с дальнейшими Test/cold imports. Локальный interleaved
reader требует отдельного расширения. Текущие научные процессы не изменены.
Полные P8/P7,10partial P6 и итоговая цель остаются открытыми.