# 10 Australian businesses without websites: concept sites

Open `index.html` for a showcase of all ten. Each site is one self-contained HTML file in `sites/<slug>/index.html`. There is no build step to view them; it works straight from disk or any static host.

## The businesses

| # | Business | What they do | Where | Google rating | Source profile |
|---|----------|--------------|-------|---------------|----------------|
| 1 | Revert Dent Specialist | Paintless dent repair (mobile) | Hoppers Crossing, VIC | 5.0 · 184 | [Google](https://business.google.com/v/revert-dent-specialist/010565786488209711908/8d08/_) |
| 2 | Total Bathroom Resurfacing | Bathroom & kitchen resurfacing | Melbourne, VIC | 5.0 · 14 | [Google](https://business.google.com/v/total-bathroom-resurfacing/07370710895498512332/9529/_) / [Facebook](https://www.facebook.com/p/Total-Bathroom-Resurfacing-Melbourne-100063745848744/) |
| 3 | Housedoctor | Handyman & fence repair | Melbourne east, VIC | 5.0 · 72–91 | [Google](https://business.google.com/v/housedoctor-handyman-and-fence-repair/06969829247602552746/6c60/_) |
| 4 | CKS Projects | Custom home builder | Unanderra, NSW | 5.0 · 29 | [Google](https://business.google.com/v/house-builder/01291509823577784625/7ac9/_) |
| 5 | Budget Wholesale Nursery | Online wholesale plants | Sydney, NSW | 4.9 · 103–108 | [Google](https://business.google.com/v/budget-wholesale-nursery-sydney/01722601539415722755/72b1/_) |
| 6 | Non Stop Coffee | Drive-through café | Toowoomba, QLD | 4.3 · 124–128 | [Google](https://business.google.com/v/_/AKsrIN2aTrjyQjh70nGBXJMINIApTBNMhTrLQA4oSG9zDVrfQ72YbVwCaEeS/0398/_) |
| 7 | Affordable Crack Sealing QLD | Asphalt & bitumen crack sealing | South East QLD | 5.0 · 12–13 | [Google](https://business.google.com/v/affordable-crack-sealing-qld/04675642602911873834/3ebd/_) |
| 8 | Superior Tiling | Tiling & waterproofing | Weyba Downs / Noosa, QLD | 4.9 · 18 | [Google](https://business.google.com/v/superior-tiling/03647788741045222027/e8d6/_) |
| 9 | Scothern's Electrical | Electrical, air con & solar | Seacliff Park, SA | 4.9 · 153 | [Google](https://business.google.com/v/scotherns-electrical-data-services/04203168707808015805/c4ba/_) |
| 10 | A.C.T. Carpet & Floor Cleaners | Carpet, tile & water damage | Hawker, ACT | 5.0 · ~265 | [Google](https://business.google.com/v/a-c-t-carpet-and-floor-cleaners/01150739613280647182/ee3c/_) |

**How "no website" was checked:** each business turned up only as a Google Business Profile, plus directory, Facebook or Uber Eats listings. A search for its name, and where it applied a likely domain, found no site of its own. Three early candidates (Incite Plastering, Mick Brewer Tree Services and Exclusive Refurb Solutions) turned out to have websites and were dropped. Directory data goes stale, so confirm with each owner first.

## What is real and what isn't

- **Real (from public listings):** names, categories, locations, phone numbers where listed, ratings and review counts as of Dec 2026, services, service areas, and stated claims such as years of experience, the 7-year guarantee, the builder licence, "fully insured" and 24/7 callouts.
- **Review quotes** are short verbatim fragments from public Google reviews. They carry no reviewer names. The "What customers mention most" chips summarise review themes and are not quotes.
- **Written for the sites:** headlines, section copy and the "how it works" steps. These are marketing copy built from the facts above.
- **No photos.** None were available to use, so each site uses animated canvas artwork and icons instead. Swap in the owner's own job photos for the biggest upgrade.

### Confirm with the owner before launch
- Non Stop Coffee: opening hours come from a third-party directory. Directories also list a second phone number, 07 4613 1167.
- CKS Projects: two phone numbers appear online (0468 080 469 and 0416 978 669).
- Housedoctor: the phone number comes from one directory. The address varies between Ashburton and Mount Waverley.
- Phone and email for Total Bathroom Resurfacing, Budget Wholesale Nursery, Affordable Crack Sealing, Superior Tiling, Scothern's and A.C.T. Carpet. These weren't public, so their sites currently link to Google or Facebook.

## Features (every site)
Preloader, scroll progress bar, glass nav, masked word-reveal headline and a per-business animated canvas hero. The effects are hail/chrome, bubbles, sawdust, blueprint network, falling leaves, coffee steam, growing asphalt cracks, interactive tiles and electric sparks. There's also a 3D tilt hero card with floating stat chips, an area marquee, animated counters, spotlight tilt cards, a scroll-drawn process timeline and a sticky rating card with stars that light up. Plus service-area chips with a radar animation, an hours table with a live "Open now" badge (Non Stop Coffee), a smooth FAQ accordion and a quote form. The form opens SMS with the message pre-filled, or copies it and opens the profile. Rounding it out: a mobile call bar, LocalBusiness schema.org data, `prefers-reduced-motion` support and a responsive layout.

## Editing
Content lives in `data.py`. Layout is in `build.py`, styles in `site.css` and animations in `site.js`. Rebuild with:

```
python3 build.py
```
