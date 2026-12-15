r"""

 _______  _______         _______  _______  _______  _______  _______  _______  _______
(  ___  )(  ____ \       (  ____ \(  ____ \(  ____ )(  ___  )(  ____ )(  ____ \(  ____ )
| (   ) || (    \/       | (    \/| (    \/| (    )|| (   ) || (    )|| (    \/| (    )|
| |   | || (__     _____ | (_____ | |      | (____)|| (___) || (____)|| (__    | (____)|
| |   | ||  __)   (_____)(_____  )| |      |     __)|  ___  ||  _____)|  __)   |     __)
| |   | || (                   ) || |      | (\ (   | (   ) || (      | (      | (\ (
| (___) || )             /\____) || (____/\| ) \ \__| )   ( || )      | (____/\| ) \ \__
(_______)|/              \_______)(_______/|/   \__/|/     \||/       (_______/|/   \__/

"""

import arrow

dateNow = None
dateDict = None


def setDateNow():
    global dateNow
    dateNow = arrow.now()


def convert_local_time(date: str):
    return arrow.get(date, tzinfo="UTC").to("local").float_timestamp


def get_current_time():
    return arrow.get(tzinfo="UTC").to("local").float_timestamp


def getLogDate():
    global dateDict
    return dateDict


def setLogDate(dateDict_=None):
    global dateDict
    if dateDict_:
        dateDict = dateDict_
    elif not getLogDate():
        setDateNow()
        dateDict = {
            "day": dateNow.format("YYYY-MM-DD"),
            "now": dateNow.format("YYYY-MM-DD_HH.mm.ss"),
        }


def resetLogDate():
    global dateDict
    dateDict = None
    setLogDate()


def duration_seconds(value):
    """Seconds from the database's DD:HH:MM:SS, legacy HH:MM:SS or numeric seconds."""
    if isinstance(value, (int, float)):
        return float(value)
    if not value:
        return 0.0
    parts = str(value).split(":")
    if len(parts) == 3:
        parts.insert(0, "0")
    if len(parts) != 4:
        return 0.0
    try:
        days, hours, minutes, seconds = map(int, parts)
    except ValueError:
        return 0.0
    return float(days * 86400 + hours * 3600 + minutes * 60 + seconds)


def format_seconds(total_seconds):
    """
    Formats a given time in seconds to "dd:hh:mm:ss" format.

    Args:
        total_seconds: The total number of seconds to be formatted.

    Returns:
        A string representing the formatted time in "dd:hh:mm:ss" format.
    """
    # Calculate days
    days = total_seconds // 86400
    # Remaining seconds after days
    remaining_seconds = total_seconds % 86400
    # Calculate hours
    hours = remaining_seconds // 3600
    # Remaining seconds after hours
    remaining_seconds = remaining_seconds % 3600
    # Calculate minutes
    minutes = remaining_seconds // 60
    # Remaining seconds
    seconds = remaining_seconds % 60
    # Format the output string
    return f"{days:02d}:{hours:02d}:{minutes:02d}:{seconds:02d}"
