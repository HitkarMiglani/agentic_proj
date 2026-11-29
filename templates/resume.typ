#let data = json("snapshot.json")

#let margin-x = 1.6cm
#set page(paper: "a4", margin: (x: margin-x, y: 1.4cm))
#set text(font: ("Liberation Sans", "Arial"), size: 10pt, lang: "en")
#set par(leading: 0.45em, spacing: 0.5em, justify: false)

#let heading-line(title) = {
  v(0.35em)
  text(weight: "bold", size: 10.5pt)[#upper(title)]
  v(-0.55em)
  line(length: 100%, stroke: 0.5pt)
  v(-0.15em)
}

// Measures how many lines a bullet occupies; read back with `typst query <bullet-lines>`.
#let bullet-lines(id, body) = context {
  let width = page.width - margin-x * 2 - 1.2em
  let one = measure(block(width: width)[A]).height
  let used = measure(block(width: width, body)).height
  [#metadata((id: id, lines: calc.round((used + par.leading.to-absolute()) / (one + par.leading.to-absolute())))) <bullet-lines>]
}

#align(center)[
  #text(size: 16pt, weight: "bold")[#data.header.name] \
  #text(size: 9.5pt)[
    #(
      (data.header.headline, data.header.location, data.header.email, data.header.phone)
        .filter(x => x != "")
        .join(" | ")
    )
  ]
]

#if data.education.len() > 0 [
  #heading-line("Education")
  #for e in data.education [
    #grid(columns: (1fr, auto), [*#e.institution* - #e.degree], [#e.period])
  ]
]

#if data.skills.len() > 0 [
  #heading-line("Skills")
  #for s in data.skills [
    *#s.group:* #s.names.join(", ") \
  ]
]

#for kind in (("role", "Experience"), ("project", "Projects")) [
  #let groups = data.groups.filter(g => g.kind == kind.at(0))
  #if groups.len() > 0 [
    #heading-line(kind.at(1))
    #for g in groups [
      #grid(
        columns: (1fr, auto),
        [*#g.title*#if g.org != "" [, #g.org]],
        [#g.period],
      )
      #for b in g.bullets [
        #bullet-lines(b.id, b.text)
        - #b.text
      ]
    ]
  ]
]

#for s in data.sections [
  #heading-line(s.title)
  #for item in s.items [
    - #item
  ]
]
