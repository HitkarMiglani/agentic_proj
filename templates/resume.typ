#let data = json("snapshot.json")

#let margin-x = 0.7cm
#let margin-y = 0.7cm
#let entry-pad = 0.15cm
#let bullet-indent = 1em
#set page(paper: "a4", margin: (x: margin-x, y: margin-y))
#set text(font: ("Charis SIL", "Charter", "Georgia", "Liberation Serif"), size: 11pt, lang: "en", hyphenate: false)
#set par(leading: 0.65em, spacing: 0.65em, justify: true)
#set list(marker: text(size: 0.7em)[•], indent: 0pt, body-indent: 0.5em, spacing: 0.65em)

#let heading-line(title) = block(above: 1.15em, below: 0.65em, sticky: true)[
  #pad(left: -0.1cm)[#text(weight: "bold", size: 13pt)[#title]]
  #v(-0.35em)
  #line(length: 100%, stroke: 0.6pt)
]

#let contact-link(value) = {
  if value.starts-with("http") { link(value, value.replace(regex("^https?://(www\\.)?"), "")) }
  else if value.contains("@") { link("mailto:" + value, value) }
  else if value.starts-with("+") or value.starts-with("(") or value.starts-with("0") { link("tel:" + value.replace(" ", ""), value) }
  else { value }
}

#let two-col(start, end) = grid(columns: (1fr, auto), start, align(right)[#end])

#let group-head(g) = two-col([*#if g.org != "" [#g.org] else [#g.title]*], [#g.period])

// Measures how many lines a bullet occupies; read back with `typst query <bullet-lines>`.
#let bullet-lines(id, body) = context {
  let width = page.width - margin-x * 2 - entry-pad * 2 - bullet-indent
  let one = measure(block(width: width)[A]).height
  let used = measure(block(width: width, body)).height
  [#metadata((id: id, lines: calc.round((used + par.leading.to-absolute()) / (one + par.leading.to-absolute())))) <bullet-lines>]
}

#align(center)[
  #text(size: 24pt, weight: "bold")[#data.header.name]
  #v(-0.7em)
  #text(size: 10.5pt)[
    #(
      ((data.header.headline, data.header.location, data.header.email, data.header.phone)
        + data.header.at("links", default: ()))
        .filter(x => x != "")
        .map(contact-link)
        .join([ #h(0.3em)|#h(0.3em) ])
    )
  ]
]

#if data.education.len() > 0 [
  #heading-line("Education")
  #pad(x: entry-pad)[
    #for e in data.education [
      #two-col([*#e.institution*, #e.degree], [#e.period])
      #if e.details != "" [
        #list([#e.details])
      ]
    ]
  ]
]

#if data.skills.len() > 0 [
  #heading-line("Skill-Set")
  #pad(x: entry-pad)[
    #for s in data.skills [
      *#s.group:* #s.names.join(", ") \
    ]
  ]
]

#for kind in (("role", "Experience"), ("project", "Projects")) [
  #let groups = data.groups.filter(g => g.kind == kind.at(0))
  #if groups.len() > 0 [
    #heading-line(kind.at(1))
    #for g in groups [
      #pad(x: entry-pad)[
        #block(above: 0.7em, below: 0.7em, sticky: true)[
          #group-head(g)
          #if g.org != "" [#g.title]
        ]
        #for b in g.bullets [
          #bullet-lines(b.id, b.text)
          #list([#b.text])
        ]
      ]
    ]
  ]
]

#for s in data.sections [
  #heading-line(s.title)
  #pad(x: entry-pad)[
    #for item in s.items [
      #list([#item])
    ]
  ]
]
