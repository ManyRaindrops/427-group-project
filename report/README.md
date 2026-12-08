# Report

Our written report: 4 pages max. `main.tex` builds the whole thing. Each person writes their part in their own folder, and `main.tex` pulls the parts in.

## Sections

| Section | What goes in it | Who |
| --- | --- | --- |
| Abstract | A short summary of the report | Anh |
| Introduction | Motivation and problem statement | Samuel |
| Notation and Model | The notation, and how we model the problem with course concepts | Leon |
| Proposed Solution | The main techniques we used | Ryan; John (What the Seating Results Mean) |
| Conclusion and Future Work | What we found and where it could go next | Bertrand |

Put your name in the Who column when you take a section.

## Add your part

1. Make a folder in `report/` named `YourName_PARTS`, like `Leon_PARTS`.
2. Write your section in a `.tex` file in that folder, for example `YourName_PARTS/introduction.tex`.
   Write only the body. No `\documentclass`, no `\begin{document}`, no `\section{...}`: `main.tex` already has those.
3. In `main.tex`, find your section and replace its `\placeholder{...}` line with `\input{YourName_PARTS/introduction}`.
4. Push. Figures go in your own folder too: `\includegraphics[width=\linewidth]{YourName_PARTS/chart.png}`.

On the GitHub website: **Add file → Create new file** and type `report/YourName_PARTS/introduction.tex` as the name. The slashes create the folder.

## Get the PDF

- **No install:** every push that changes `report/` builds the PDF on GitHub. Open the **Actions** tab, click the latest **Build report** run, and download `report-pdf` at the bottom.
- **Overleaf:** upload the `report` folder as a new project and set `main.tex` as the main file.
- **Locally:** run `pdflatex main.tex` twice from inside `report/`.

Gray `[... goes here]` text marks a section nobody has written yet.
