# Согласованное замыкание выпуска R1–R4, 11.12.2026

Кодовое замыкание Root: `7d739a1cf24a1db415ccec029ae3e4539916bd7a`. Содержащий этот отчёт Root no-ff merge публикуется в origin/dendr_timelearner, затем синхронизируется origin/develop. Окончательный Root SHA определяется опубликованным merge; таблица не пытается включить собственный commit hash.

| Репозиторий | origin/dendr_timelearner и gitlink | origin/develop |
|---|---|---|
| Bin | `25df245775310b8f064950287396721554351799` | `be767f79880bfee6a3bc6f042425dfbdea4da5f2` |
| Libraries/Nmsdk-PulseLib | `6f35ea1090ad1b22b971bded0bfe4455dd3c9d82` | `5e69cfc9338f7264c0000f15db117e1b6b8784db` |
| Libraries/Rdk-BasicLib | `767495af87dd35ca8e856b8b4f5b9f7fa053b11f` | `29cb669d94c2a12623533991794201b338d06141` |
| Rdk | `c24627e3d0574004c7c917225c4799a6ce0b08f9` | `4686dcd63ad055cc0351f2c1afbd58f8471f3c67` |
| Libraries/Nmsdk-MotionControlLib | `85e4494e8596b0998feebff7da2f8d421a6df66f` (не изменён; exact commit fetched from origin) | Не менялся |
| Libraries/Rdk-CvBasicLib | `c471297811367abd348c6258bdaeaf8e1a40c7bd` (не изменён; exact commit fetched from origin) | Не менялся |
| Libraries/Rdk-HardwareLib | `de40b008e990105856726e01230dde19f42a90a9` (не изменён; exact commit fetched from origin) | Не менялся |

Все четыре target merge имеют два родителя: прежний origin/dendr_timelearner и принятый feature head; их trees совпадают с проверенными feature trees. Develop merges также no-ff и имеют те же trees. Три остальных commits получены из origin в отдельные shallow blob-filtered repositories без checkout.

Нативные исходники и сборочные сценарии совпадают с выполненными LinuxSDK-f4/WindowsSDK-a12. Source qualification сравнивает целые child trees и все остальные Root blobs вне Docs/Scripts/gitlinks; восемь изменённых Python-файлов связаны с qualification commits. Это проверка композиции, не новая сборка бинарников на Root merge SHA; Git version metadata при будущей пересборке может отличаться.

Основная пользовательская копия autoPreset и frozen SDK/runtime исследований не переключались. Root dendr_timelearner, уже открытый в другом worktree, не переключается: публикация выполняется из собственного work/recording/08-rollout. Никакие force push, rebase, squash или cherry-pick при выпуске не использовались.
