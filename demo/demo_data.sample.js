// Placeholder data for UI development only. Not real recommendations or results.
window.DEMO_DATA = {
  profile: {
    n_playlist: 100, n_matched: 40,
    top_artists: [{ name: "Example Artist A", count: 12 }, { name: "Example Artist B", count: 8 }],
    top_genres: [{ name: "rock", count: 30 }, { name: "pop", count: 18 }]
  },
  lists: {
    cf: [{ title: "Example Song 1", artist: "Example Artist C", genres: ["rock"], spotify_id: "", reason: "Example reason" }],
    taste: [{ title: "Example Song 2", artist: "Example Artist D", genres: ["indie"], spotify_id: "", reason: "Example reason" }],
    content: [{ title: "Example Song 3", artist: "Example Artist E", genres: ["pop"], spotify_id: "", reason: "Example reason" }],
    repeat: [{ title: "Example Song 4", artist: "Example Artist A", genres: ["rock"], spotify_id: "", reason: "Example reason" }],
    mixed: [
      { title: "Example Song 1", artist: "Example Artist C", genres: ["rock"], spotify_id: "", reason: "Example reason", source: "cf" },
      { title: "Example Song 2", artist: "Example Artist D", genres: ["indie"], spotify_id: "", reason: "Example reason", source: "taste" }
    ]
  }
};
