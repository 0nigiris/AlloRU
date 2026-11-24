# AlloRU

[Allo](https://github.com/joshpuckett/allo) Джоша Пакетта с кириллицей. Всё, что есть в Allo,
осталось как было: три оси (оптический размер, насыщенность, округлость), 18 статических
начертаний с наклонными, табличные цифры и прочие функции OpenType. Добавлены русский,
украинский и белорусский алфавиты: 80 букв во всех мастерах.

Allo with Cyrillic (Russian, Ukrainian, Belarusian). Everything else is Allo as released.

## Откуда кириллица

Allo нарисован на основе [Inter](https://github.com/rsms/inter), а у Inter кириллица есть. Скрипт
`scripts/add_cyrillic.py` переносит её так:

- буквы, которые у Inter совпадают с латиницей (А, В, Е, О, Р, С, а, е, о, р, с, у…), становятся
  ссылками на латинские глифы Allo и попадают в те же группы кернинга;
- остальные (Б, Г, Д, Ж, Л, Я, б, в, д, ж…) берутся контуром Inter в той же точке осей, что и
  мастер Allo. Ниже оптического размера 14, где у Inter оси нет, она продолжается линейно;
- выпуклые углы скругляются тем же правилом, что у Allo: радиус берётся из буквы E этого
  мастера и не превышает половины стороны, поэтому при округлости 100 концы штрихов становятся
  полукругами;
- поля подгоняются под Allo по разнице с Inter на H (прописные) и n (строчные).

Чего пока нет: кернинга для собственно кириллических пар (Г, Т, У с соседями) и ручной доводки
отдельных букв. Это первая версия.

## Шрифты

| папка | что внутри |
|---|---|
| `fonts/otf` | 18 статических начертаний, от Thin до Black, у каждого есть Oblique |
| `fonts/variable` | `AlloRUVariable.ttf`: все оптические размеры, насыщенности и округлости |
| `fonts/webfonts` | то же в WOFF2 и `AlloRUVariableFriendly.woff2` (округлость 50, вдвое меньше) |

Семейства называются **AlloRU** и **AlloRU Variable**, поэтому ставятся рядом с оригинальным Allo
и не подменяют его.

```css
@font-face {
  font-family: "AlloRU";
  src: url("AlloRUVariable.woff2") format("woff2");
  font-weight: 100 900;
  font-display: swap;
}
body { font-family: "AlloRU", system-ui, sans-serif; }
```

## Сборка

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/add_cyrillic.py      # кириллица в sources/
SOURCE_DATE_EPOCH=$(python3 -c "import json;print(json.load(open('release.json'))['sourceDateEpoch'])") \
  .venv/bin/python build.py                    # шрифты в fonts/
```

Скрипт можно запускать повторно: он пересоздаёт кириллические глифы заново. Контуры Inter лежат
в `sources/inter/InterVariable.ttf` (Inter 4.1).

## Лицензия

SIL Open Font License 1.1, как у Allo и Inter (`OFL.txt`). Авторы: Josh Puckett (Allo),
The Inter Project Authors (Inter, в том числе формы кириллицы), 0nigiris (перенос кириллицы).
