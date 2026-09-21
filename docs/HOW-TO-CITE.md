# How to cite / Як цитувати / Как цитировать

<a id="reference"></a>

## Reference (EN / UK / RU)

Use the requested bibliographic form from [README](../README.md):

> Ivitskiy, I. (2026). *Ivitskiy Ads Lab Google Ads Panel & Benchmark Compilation 2026* (Version 1.0) [Data set]. Hugging Face. https://huggingface.co/datasets/ivitskiy/google-ads-benchmark-2026

Dataset version: **1.0** ([CITATION.cff](../CITATION.cff)), public release 2026-09-21. There is no DOI for this release by the owner's decision; cite the Hugging Face record above and, where useful, the canonical page (https://ivitskiy.com/blog/en/google-ads-benchmarks-2026/) or the GitHub mirror (https://github.com/ivitskiy/google-ads-benchmark-2026). Name the version and, for exact reproducibility, the file hashes in [REPRODUCE.md](REPRODUCE.md).

UK: Зберігайте наведений бібліографічний запис і назву датасету. DOI у цього релізу немає за рішенням власника; посилайтеся на запис Hugging Face, за потреби додайте канонічну сторінку або дзеркало GitHub, версію та хеші файлів.

RU: Сохраняйте приведённую библиографическую запись и название датасета. DOI у этого релиза нет по решению владельца; ссылайтесь на запись Hugging Face, при необходимости добавляйте каноническую страницу или зеркало GitHub, версию и хеши файлов.

## EN

Rule: **number + period + sample + reference**. Include the estimator/unit, eligibility conditions and scope caveat. Say “this convenience sample”, not a market norm. Distinguish an advertiser median, campaign median and ratio of sums. A source year in the compilation is not necessarily its data window. For a compilation value, cite both the dataset and the row's original source, retaining its geography, sample and metric definition. Never relabel an account-defined conversion as a qualified lead.

These examples quote stored CSV values. Full sample rules and unresolved period boundaries are in [APPLICABILITY.md](APPLICABILITY.md); LOO and spend concentration are unavailable. “Eligible” below means positive campaign cost, at least five conversions and a qualifying positive target under the shipped ETL.

<!-- BEGIN EXAMPLES_EN -->

1. In the release's stated 2023–2025 waste window, the median tracked zero-attributed-conversion spend share was 39.4% across 84 advertiser entities (pooled share 22.3%) in a convenience sample with business country not recorded; the audit-source dates are not independently verifiable from the CSV ([Ivitskiy, 2026](#reference)).
2. For January–May 2026, the median achieved CPA / target CPA ratio was 1.029 across 239 eligible campaigns from 23 advertiser entities, relative to a July 2026 target snapshot; this convenience sample does not isolate an algorithm effect ([Ivitskiy, 2026](#reference)).
3. For January–May 2026, the median of advertiser campaign-median tCPA ratios was 0.977 across 23 advertiser entities in the same eligible sample, relative to a July 2026 target snapshot; business country is not recorded and advertiser LOO sensitivity is unavailable ([Ivitskiy, 2026](#reference)).

<!-- END EXAMPLES_EN -->

## UK

Правило: **число + період + вибірка + посилання**. Зазначайте показник, одиницю аналізу, умови відбору й межі застосовності. Медіана рекламодавців, медіана кампаній і відношення сум відповідають на різні запитання. Це невипадкова вибірка, а не норма ринку. Для числа з компіляції цитуйте також першоджерело рядка, зберігаючи його період, географію та визначення метрики; рік звіту не обов'язково є роком даних. Не називайте конверсію кваліфікованим лідом без підтвердження.

Приклади відтворюють значення CSV. «Відібрані» кампанії мають додатні витрати, щонайменше п'ять конверсій і відповідну додатну ціль за ETL. Повні обмеження — в [APPLICABILITY.md](APPLICABILITY.md).

<!-- BEGIN EXAMPLES_UK -->

1. У заявленому в релізі вікні waste за 2023–2025 роки медіанна частка витрат на видимі пошукові запити без атрибутованих конверсій становила 39.4% для 84 сутностей рекламодавців (відношення сум — 22.3%) у невипадковій вибірці, де країну бізнесу не записано; дати аудиторської частини неможливо незалежно перевірити за CSV ([Ivitskiy, 2026](#reference)).
2. За січень–травень 2026 року медіана відношення фактичної CPA до цільової CPA становила 1.029 для 239 відібраних кампаній від 23 сутностей рекламодавців відносно знімка цілей за липень 2026 року; ця невипадкова вибірка не дає змоги відокремити ефект алгоритму ([Ivitskiy, 2026](#reference)).
3. За січень–травень 2026 року медіана індивідуальних медіан кампаній за відношенням tCPA становила 0.977 для 23 сутностей рекламодавців у тій самій відібраній вибірці відносно знімка цілей за липень 2026 року; країну бізнесу не записано, а чутливість до виключення одного рекламодавця не визначено ([Ivitskiy, 2026](#reference)).

<!-- END EXAMPLES_UK -->

## RU

Правило: **число + период + выборка + ссылка**. Указывайте показатель, единицу анализа, условия отбора и границы применимости. Медиана рекламодателей, медиана кампаний и отношение сумм отвечают на разные вопросы. Это неслучайная выборка, а не норма рынка. Для числа из компиляции цитируйте также первоисточник строки, сохраняя его период, географию и определение метрики; год отчёта не обязательно является годом данных. Не называйте конверсию квалифицированным лидом без подтверждения.

Примеры воспроизводят значения CSV. «Отобранные» кампании имеют положительные расходы, не менее пяти конверсий и подходящую положительную цель по ETL. Полные ограничения — в [APPLICABILITY.md](APPLICABILITY.md).

<!-- BEGIN EXAMPLES_RU -->

1. В заявленном в релизе окне waste за 2023–2025 годы медианная доля расходов на видимые поисковые запросы без атрибутированных конверсий составила 39.4% для 84 сущностей рекламодателей (отношение сумм — 22.3%) в неслучайной выборке, где страна бизнеса не записана; даты аудиторской части нельзя независимо проверить по CSV ([Ivitskiy, 2026](#reference)).
2. За январь–май 2026 года медиана отношения фактической CPA к целевой CPA составила 1.029 для 239 отобранных кампаний от 23 сущностей рекламодателей относительно снимка целей за июль 2026 года; эта неслучайная выборка не позволяет выделить эффект алгоритма ([Ivitskiy, 2026](#reference)).
3. За январь–май 2026 года медиана индивидуальных медиан кампаний по отношению tCPA составила 0.977 для 23 сущностей рекламодателей в той же отобранной выборке относительно снимка целей за июль 2026 года; страна бизнеса не записана, а чувствительность к исключению одного рекламодателя не определена ([Ivitskiy, 2026](#reference)).

<!-- END EXAMPLES_RU -->
