```
WORKS ON legner.beer:41431



Here's a quick reference of all routes and what to send in Postman:

**Artists**
```
GET  /catalog/artists
GET  /catalog/artists/<id>
POST /catalog/artists        → { "name": "Pink Floyd", "country": "UK", "formed_year": 1965 }
```

**Genres**
```
GET  /catalog/genres
POST /catalog/genres         → { "name": "Psychedelic Rock", "description": "..." }
```

**Labels**
```
GET  /catalog/labels
POST /catalog/labels         → { "name": "Harvest Records", "country": "UK", "founded_year": 1969 }
```

```
**Albums**
GET  /catalog/albums
GET  /catalog/albums/<id>    → also returns tracks, genres, vinyl pressings
POST /catalog/albums         → { "title": "The Dark Side of the Moon", "artist_id": "...", "release_year": 1973, "genre_ids": ["..."] }
```

```
**Tracks**
POST /catalog/albums/<id>/tracks → { "track_number": 1, "title": "Speak to Me", "duration_seconds": 68 }
```

```
**Vinyl records**
GET  /catalog/vinyl
GET  /catalog/vinyl/<id>
POST /catalog/vinyl          → { "album_id": "...", "format": "LP", "color": "Black", "condition": "NM", "pressing_year": 1973, "rpm": 33 }
```


Full route reference:

**Collections**
```
GET    /collections                          → your own collections
GET    /collections/<id>                     → one collection + items
GET    /collections/user/<user_id>           → public collections of any user
POST   /collections                          → create collection
PATCH  /collections/<id>                     → rename / toggle public
DELETE /collections/<id>                     → delete collection
```

**Items**
```
POST   /collections/<id>/items               → { "vinyl_id": "...", "personal_note": "..." }
DELETE /collections/<id>/items/<vinyl_id>    → remove vinyl from collection
```

**Sharing**
```
POST   /collections/<id>/share               → { "username": "anna" }
DELETE /collections/<id>/share/<username>    → unshare
GET    /collections/shared-with-me           → collections shared with you
```

**Follows**
```
POST   /collections/follow/<username>        → follow a user
DELETE /collections/follow/<username>        → unfollow
GET    /collections/following                → public collections of people you follow
```

That's the full backend done! Here's where you stand now:
```
✓ Auth       — register, verify, login, logout
✓ Profile    — protected user info
✓ Catalog    — artists, genres, labels, albums, tracks, vinyl
✓ Collections — create, manage, share, follow