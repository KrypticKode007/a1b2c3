from core.event_bus import EventBus
from core.voice_history import PersistentVoiceHistory

def test_m10_persistent_voice_history_roundtrip(tmp_path):
    db_file = str(tmp_path / "voice.db")
    bus = EventBus()

    vh1 = PersistentVoiceHistory(bus=bus, db_path=db_file)
    vh1.log_turn("You", "Good morning Auren")
    vh1.log_turn("Auren", "Good morning. All systems nominal.")
    vh1.close()

    # Reopen from SQLite to confirm persistence across restarts
    vh2 = PersistentVoiceHistory(bus=bus, db_path=db_file)
    try:
        turns = vh2.recent_turns(limit=10)
        assert len(turns) == 2
        assert turns[0]["speaker"] == "You"
        assert turns[1]["text"] == "Good morning. All systems nominal."
    finally:
        vh2.close()
