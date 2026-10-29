from student.scheduling import get_schedule_instructions


def test_schedule_instructions_mention_career_send():
    text = get_schedule_instructions()
    assert "career --send" in text
    assert "Monday" in text
    assert "8:00" in text
