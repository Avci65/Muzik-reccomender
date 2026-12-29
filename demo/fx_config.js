// One switch per optional feature. Set a value to false to turn that feature off; nothing else changes.
window.DemoFxConfig = {
  theme: true,       // white (default) or dark with ?theme=white|dark; false gives the look of style.css
  fit: true,         // tighter layout on low presentation screens (1366x768)
  anim_replay: false, // older step-by-step replay; card_deal takes its place
  card_deal: true,   // the four rankings deal cards into the list in "How this list was built"
  holo_map: true,    // the map drawn as a hologram; false (or ?map=flat) gives the flat map
  map_grid: false,   // grid, letters and numbers on the map and the "square E2" texts
  anim_mood: true,   // map transition when the mood changes
  anim_charts: true, // charts draw in on the Evidence page
  intro: false,      // short skippable intro on the Profile page; off, it came back too often
  evidence_look: true, // topic bar on top, answer cards and larger charts on the Evidence page
  profile_cta: true, // button from the profile to its recommendations
  i18n: true,        // Turkish with ?lang=tr
  toolbar: true,     // language and colour icons in the top bar
  views: true,       // simple view and "How it works" view on Recommendations
  feedback: true,    // "Not for me" and "Rank by" on Recommendations
  compare_panel: true, // all pairs, list averages and taste strengths in "Compare two methods"
  upload: true,      // "Add a listener" on the Profile page: Spotify history or playlist files; needs catalog_data.js
  person_compare: true, // playlist against history of one person; only with both in the local playlist_data.js
  live_songs: true,  // search, add and play songs; needs the local file catalog_data.js
  turkish: true,     // second model for Turkish songs, woven into the lists by rank; not evaluated; needs turkish_data.js
  track_world: true // details open in the list row, "Enter the track" (3D), small bodies on the map, 2D/3D and zoom
};
