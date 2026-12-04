// Layout für das Protokoll – VU Angewandte Fernerkundung, AFE Gruppe 3
//
// Verwendung im Dokument:
//   #import "layout.typ": *
//   #show: layout            // ganz oben, gilt für das gesamte Dokument
//   ...Titelseite, Inhaltsverzeichnis...
//   #show: hauptteil         // ab hier Kopfzeile + Seitenzahlen ab 1

// ---------- Farben & Hilfsfunktionen ----------
#let akzent = rgb("#006699") // TU-Blau

#let quelle(n, ziel) = link(ziel, "[" + str(n) + "]")

// Zusammengesetztes Bild mit Teilbild-Labels (a), (b), ... über den Panels
#let panels(pfad, labels, width: 100%) = align(center, block(width: width)[
  #grid(columns: (1fr,) * labels.len(), ..labels.map(l => align(center, text(size: 10.5pt, weight: "bold", l))))
  #v(2pt)
  #image(pfad, width: 100%)
])

// Platzhalter für noch fehlende Bilder
#let fehlt(name) = align(center, rect(width: 80%, height: 6cm, fill: luma(230), stroke: luma(150))[
  #align(center + horizon)[TODO: Bild fehlt (#raw(name))]
])

// ---------- Gesamtlayout ----------
#let layout(body) = {
  set page(paper: "a4", margin: (left: 25mm, right: 25mm, top: 20mm, bottom: 20mm), numbering: none)

  // Grundlayout
  set text(font: ("Times New Roman", "TeX Gyre Termes", "Liberation Serif"), size: 11.5pt, lang: "de")
  set par(justify: true, leading: 0.68em, spacing: 1.1em)
  set math.equation(numbering: "(1)")
  show math.equation.where(block: true): set block(above: 1.1em, below: 1.1em)
  show link: set text(fill: akzent)
  show raw.where(block: false): set text(size: 10.5pt)

  // Überschriften
  set heading(numbering: "1.1")
  show heading: set text(fill: akzent)
  show heading.where(level: 1): it => {
    set text(size: 15pt, weight: "bold")
    block(above: 1.8em, below: 1em, it)
  }
  show heading.where(level: 2): it => {
    set text(size: 12.5pt, weight: "bold")
    block(above: 1.4em, below: 0.8em, it)
  }

  // Abbildungen & Tabellen
  set figure(gap: 0.8em)
  show figure: set block(above: 1.6em, below: 1.6em)
  show figure.where(kind: table): set block(above: 1.1em, below: 1.1em)
  show figure.where(kind: table): set figure.caption(position: bottom)
  set figure.caption(separator: [: ])
  show figure.caption: it => {
    set text(size: 10pt)
    set par(justify: true, leading: 0.55em)
    block(width: 100%, inset: (x: 4mm))[
      #text(weight: "bold", fill: akzent)[#it.supplement #context it.counter.display(it.numbering)#it.separator]#it.body
    ]
  }
  set table(
    stroke: none,
    inset: (x: 6pt, y: 5pt),
    align: (x, y) => if x == 0 { left } else { right },
    fill: (x, y) => if y > 0 and calc.even(y) { luma(245) },
  )
  show table: set text(size: 10.5pt)

  // Inhaltsverzeichnis
  show outline.entry.where(level: 1): it => {
    v(0.9em, weak: true)
    strong(it)
  }

  body
}

// ---------- Hauptteil: Kopfzeile + Seitenzahlen ----------
#let hauptteil(body) = {
  set page(
    numbering: "1",
    number-align: bottom + center,
    header: context {
      set text(size: 9pt, fill: luma(110))
      grid(columns: (1fr, 1fr), align: (left, right),
        [VU Angewandte Fernerkundung – Abgabe 1], [AFE Gruppe 3])
      v(-0.6em)
      line(length: 100%, stroke: 0.4pt + luma(170))
    },
  )
  counter(page).update(1)
  body
}
