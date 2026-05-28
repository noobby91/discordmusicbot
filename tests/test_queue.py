import pytest

from discord_music_bot.music.errors import QueueLimitReachedError
from discord_music_bot.music.models import Track
from discord_music_bot.music.queue import TrackQueue


def make_track(index: int) -> Track:
    return Track(
        title=f"Track {index}",
        playback_url=f"https://example.com/{index}",
        webpage_url=None,
        duration_seconds=index,
        requester_id=index,
        source_label="test",
    )


@pytest.mark.asyncio
async def test_track_queue_preserves_order() -> None:
    queue = TrackQueue(queue_limit=5)
    await queue.put(make_track(1))
    await queue.put(make_track(2))

    first = await queue.get()
    second = await queue.get()

    assert first.title == "Track 1"
    assert second.title == "Track 2"


@pytest.mark.asyncio
async def test_track_queue_times_out_when_empty() -> None:
    queue = TrackQueue(queue_limit=5)

    with pytest.raises(TimeoutError):
        await queue.get(timeout=1)


@pytest.mark.asyncio
async def test_track_queue_put_many_preserves_order() -> None:
    queue = TrackQueue(queue_limit=5)
    added_count = await queue.put_many([make_track(1), make_track(2), make_track(3)])

    assert added_count == 3

    assert (await queue.get()).title == "Track 1"
    assert (await queue.get()).title == "Track 2"
    assert (await queue.get()).title == "Track 3"


@pytest.mark.asyncio
async def test_track_queue_put_many_is_atomic_when_full() -> None:
    queue = TrackQueue(queue_limit=2)
    await queue.put(make_track(1))

    with pytest.raises(QueueLimitReachedError):
        await queue.put_many([make_track(2), make_track(3)])

    snapshot = queue.snapshot()
    assert len(snapshot) == 1
    assert snapshot[0].title == "Track 1"


@pytest.mark.asyncio
async def test_track_queue_put_many_can_add_partially() -> None:
    queue = TrackQueue(queue_limit=2)
    await queue.put(make_track(1))

    added_count = await queue.put_many([make_track(2), make_track(3)], allow_partial=True)

    assert added_count == 1
    snapshot = queue.snapshot()
    assert len(snapshot) == 2
    assert snapshot[0].title == "Track 1"
    assert snapshot[1].title == "Track 2"
