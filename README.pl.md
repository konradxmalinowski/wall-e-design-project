# KOMPAKT-7

[![Checks](https://github.com/konradxmalinowski/wall-e-design-project/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/konradxmalinowski/wall-e-design-project/actions/workflows/ci.yml)

[Strona projektu](https://konradxmalinowski.github.io/wall-e-design-project/pl/), [English](README.md)

Model CAD robota na gąsienicach, który zbiera śmieci i prasuje je w kostki. Skrypty w Pythonie budują go we FreeCAD, a rysunki są rzutami tej samej geometrii, więc zmiana wymiaru trafia i do modelu, i na arkusze. To koncepcja: samego robota nikt nie zbudował.

![Robot i jego widok rozstrzelony](site/img/share.jpg)

## Rendery

<table>
<tr>
<td width="33%" valign="top"><img src="site/img/iso.webp" alt="Z przedniego rogu"><br>Z przedniego rogu</td>
<td width="33%" valign="top"><img src="site/img/iso-left.webp" alt="Z przodu od lewej"><br>Z przodu od lewej</td>
<td width="33%" valign="top"><img src="site/img/iso-rear.webp" alt="Z tyłu"><br>Z tyłu</td>
</tr>
<tr>
<td width="33%" valign="top"><img src="site/img/front.webp" alt="Przód"><br>Przód</td>
<td width="33%" valign="top"><img src="site/img/side.webp" alt="Prawy bok"><br>Prawy bok</td>
<td width="33%" valign="top"><img src="site/img/top.webp" alt="Góra"><br>Góra</td>
</tr>
</table>

W pełnym rozmiarze: [`presentation/renders/`](presentation/renders)

## Rysunki

Kliknij arkusz, żeby otworzyć PDF.

<table>
<tr>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_MASTER_A1.pdf"><img src="site/img/master.webp" alt="Cały robot, A1"></a><br><a href="final/KOMPAKT-7_MASTER_A1.pdf"><b>Cały robot, A1</b></a><br>Pięć rzutów, izometria, tabela części</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_1_Glowica.pdf"><img src="site/img/head.webp" alt="Głowica z kamerami, A3"></a><br><a href="final/KOMPAKT-7_A3_1_Glowica.pdf"><b>Głowica z kamerami, A3</b></a><br>Maszt i przekrój jednej kamery</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_2_Korpus.pdf"><img src="site/img/body.webp" alt="Korpus i prasa, A3"></a><br><a href="final/KOMPAKT-7_A3_2_Korpus.pdf"><b>Korpus i prasa, A3</b></a><br>Komora prasy, zawias klapy w skali 1:1</td>
</tr>
<tr>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_3_Gasienica.pdf"><img src="site/img/track.webp" alt="Gąsienica, A3"></a><br><a href="final/KOMPAKT-7_A3_3_Gasienica.pdf"><b>Gąsienica, A3</b></a><br>46 ogniw na stronę, jedno w skali 1:1</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_4_Ramie.pdf"><img src="site/img/arm.webp" alt="Ramię, A3"></a><br><a href="final/KOMPAKT-7_A3_4_Ramie.pdf"><b>Ramię, A3</b></a><br>Chwytak, przegub palca w skali 1:1</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A2_Rozstrzelony.pdf"><img src="site/img/exploded.webp" alt="Widok rozstrzelony, A2"></a><br><a href="final/KOMPAKT-7_A2_Rozstrzelony.pdf"><b>Widok rozstrzelony, A2</b></a><br>Zespoły odsunięte od korpusu</td>
</tr>
</table>

SVG i PNG: [`presentation/blueprints/`](presentation/blueprints), [`presentation/exploded/`](presentation/exploded)

## W liczbach

| | |
|---|---|
| Wymiary | 844 x 572 x 911 mm |
| Model | 324 części, 605 brył, 116 typów części |
| Gąsienice | 46 ogniw na stronę, podziałka 24 mm |
| Rysunki | 6 arkuszy, 45 wymiarów porównanych z modelem |

Nie ma elektroniki, oprogramowania sterującego, obliczeń wytrzymałości ani tolerancji.

## Pliki

| Ścieżka | Zawartość |
|---|---|
| [`final/KOMPAKT-7.step`](final/KOMPAKT-7.step) | model dla programów CAD, które czytają STEP |
| [`final/KOMPAKT-7.FCStd`](final/KOMPAKT-7.FCStd) | model FreeCAD z kolorami i tabelą parametrów |
| [`final/`](final) | powyższe pliki i arkusze w PDF |
| [`design/params.py`](design/params.py) | wszystkie wymiary projektowe, w milimetrach i stopniach |
| [`cad/scripts/`](cad/scripts) | model, rendery, rysunki, eksport arkuszy i kontrola |
| [`presentation/`](presentation) | rysunki, widok rozstrzelony i rendery |
| [`site/`](site) | strona projektu |

## Zbuduj samodzielnie

Potrzebny jest FreeCAD. Na Linuksie:

```bash
git clone https://github.com/konradxmalinowski/wall-e-design-project.git
cd wall-e-design-project
export FREECADCMD=freecadcmd
./run.sh cad/scripts/build_model.py
./run.sh cad/scripts/qa_check.py
```

Na Windowsie uruchamiaj `FreeCADCmd.exe <skrypt>`. Żeby odtworzyć wszystko, zachowaj kolejność:

1. `cad/scripts/build_model.py` zapisuje pliki FreeCAD i STEP
2. `cad/scripts/render_views.py` potrzebuje okna FreeCAD (na serwerze `xvfb-run freecad`) i zapisuje rendery
3. `cad/scripts/make_drawings.py` robi rzuty i zapisuje arkusze SVG
4. `cad/scripts/export_sheets.py` działa w zwykłym Pythonie i eksportuje PDF i PNG przez Chrome albo Edge bez okna
5. `cad/scripts/qa_check.py` sprawdza wynik

## Co jest sprawdzane

`qa_check.py` wczytuje gotowe pliki i szuka:

- niepoprawnych i pustych brył
- części, które zajmują to samo miejsce, poza stykami przewodów wypisanymi w skrypcie
- różnic między plikiem STEP a modelem w liczbie brył i objętości
- wymiarów na arkuszach, które nie zgadzają się z modelem
- brakujących plików PDF i PNG oraz PNG o zbyt małej rozdzielczości

GitHub Actions uruchamia go po każdym pushu na `main`: raz na opublikowanych plikach, raz na modelu zbudowanym ze skryptów.

## Współpraca

Zasady są w [CONTRIBUTING.md](CONTRIBUTING.md) (po angielsku). Błędy i pomysły zgłaszaj w [issues](https://github.com/konradxmalinowski/wall-e-design-project/issues).

## Licencja

Kod, model i rysunki: [MIT](LICENSE).

To projekt fanowski. Sylwetka nawiązuje do robota z filmu WALL-E. Nie ma związku z firmami Disney i Pixar i nie zawiera materiałów z filmu.
