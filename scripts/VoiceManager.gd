extends Node
## Autoload VoiceManager — plays REAL recorded offline .ogg dialogue voices & SFX
## across Windows, Android, Linux, macOS, and iOS, and emits live subtitle signals.

signal subtitle_shown(speaker: String, text: String)

var muted: bool = false
var manifest: Dictionary = {}
var _voice_player: AudioStreamPlayer
var _sfx_player: AudioStreamPlayer
var _ambience_player: AudioStreamPlayer
var _stream_cache: Dictionary = {}

func _exit_tree() -> void:
	if _voice_player != null:
		_voice_player.stop()
		_voice_player.stream = null
	if _sfx_player != null:
		_sfx_player.stop()
		_sfx_player.stream = null
	if _ambience_player != null:
		_ambience_player.stop()
		_ambience_player.stream = null
	_stream_cache.clear()

func _ready() -> void:
	_voice_player = AudioStreamPlayer.new()
	_voice_player.volume_db = 0.0
	add_child(_voice_player)

	_sfx_player = AudioStreamPlayer.new()
	_sfx_player.volume_db = -3.0
	add_child(_sfx_player)

	_ambience_player = AudioStreamPlayer.new()
	_ambience_player.volume_db = -14.0
	add_child(_ambience_player)

	var f := FileAccess.open("res://assets/audio/audio_manifest.json", FileAccess.READ)
	if f != null:
		var parsed: Variant = JSON.parse_string(f.get_as_text())
		if typeof(parsed) == TYPE_DICTIONARY:
			manifest = parsed

	_start_ambience()

func _load_stream(path: String) -> AudioStream:
	if _stream_cache.has(path):
		return _stream_cache[path]
	var s: AudioStream = ResourceLoader.load(path) as AudioStream
	if s != null:
		_stream_cache[path] = s
	return s

func _start_ambience() -> void:
	var sfx_map: Dictionary = manifest.get("sfx", {})
	if sfx_map.has("old_city_ambience_loop"):
		var st := _load_stream(str(sfx_map["old_city_ambience_loop"]))
		if st != null and st is AudioStreamOggVorbis:
			st.loop = true
			_ambience_player.stream = st
			if not muted:
				_ambience_player.play()

func set_muted(flag: bool) -> void:
	muted = flag
	if muted:
		_voice_player.stop()
		_ambience_player.stop()
	elif _ambience_player.stream != null and not _ambience_player.playing:
		_ambience_player.play()

func toggle_mute() -> bool:
	set_muted(not muted)
	return muted

func play_voice(key: String) -> void:
	var voices: Dictionary = manifest.get("voices", {})
	if not voices.has(key):
		return
	var entry: Dictionary = voices[key]
	var speaker := str(entry.get("speaker", "Old City"))
	var text := str(entry.get("text", ""))
	subtitle_shown.emit(speaker, text)
	if muted:
		return
	var st := _load_stream(str(entry.get("path", "")))
	if st != null:
		_voice_player.stream = st
		_voice_player.play()

func play_sfx(key: String) -> void:
	if muted:
		return
	var sfx_map: Dictionary = manifest.get("sfx", {})
	if not sfx_map.has(key):
		return
	var st := _load_stream(str(sfx_map[key]))
	if st != null:
		_sfx_player.stream = st
		_sfx_player.play()
