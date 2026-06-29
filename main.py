# main.py
import re
import string
from collections import Counter
from datetime import datetime

# ============================================================
# CONSTANTS & CONFIGURATION
# ============================================================
DATE_FMT = "%d/%m/%y"

# Flexible regex that supports both 12-hour (am/pm) and 24-hour formats
MESSAGE_PATTERN = r'^(\d{2}/\d{2}/\d{2}),\s(\d{1,2}:\d{2}(?:\s?[ap]m)?)\s-\s'

DELETED_PATTERNS = [
    "this message was deleted",
    "you deleted this message",
    "this message was deleted.",
    "message was deleted"
]

# Enhanced Stopwords including English and Roman Urdu / Hindi common chat terms
STOPWORDS = {
    # English
    "is", "to", "the", "a", "and", "in", "of", "on", "for", "i", "you",
    "it", "this", "that", "with", "as", "are", "was", "at", "by", "an",
    "be", "me", "my", "we", "or", "if", "so", "have", "has", "but", "from",
    "not", "your", "will", "he", "she", "they", "them", "out", "all", "about",
    # Roman Urdu / Hinglish (Added for cleaner Word Cloud)
    "hai", "h", "ka", "ki", "ke", "ko", "me", "mai", "bhi", "b", "hi", "ho", 
    "na", "ne", "tha", "thi", "gaya", "raha", "kar", "se", "kuch", "par", "ye",
    "wo", "toh", "aur", "ya", "bhai", "han", "haan", "jee", "ok", "kya"
}

# Emoji detection pattern covering standard and extended pictographs
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"  # Symbols & Pictographs
    "\U00002600-\U000027BF"  # Dingbats & Miscellaneous Symbols
    "]", flags=re.UNICODE
)

def clean_text(text):
    text = text.lower()
    text = text.translate(str.maketrans("", "", string.punctuation))
    return text

def parse_time_to_hour(time_str):
    """Parses '9:05 am' / '11:30 pm' / '14:20' style strings into 24h hour int."""
    try:
        t = time_str.strip().lower().replace(" ", "")
        # Remove unicode spacing if present
        t = t.replace("\u202f", "")
        
        # Try 12-hour format first
        if t.endswith("am") or t.endswith("pm"):
            dt = datetime.strptime(t, "%I:%M%p")
            return dt.hour
            
        # Try 24-hour format as fallback
        dt = datetime.strptime(t, "%H:%M")
        return dt.hour
    except Exception:
        return None

# ============================================================
# CORE PARSER
# ============================================================
def parse_chat(file_path="chat.txt"):
    """
    Reads and parses a WhatsApp exported chat file. Default is set to 'chat.txt'.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            chat_data = file.read()
    except FileNotFoundError:
        # Fallback if specific file structure issue occurs
        with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
            chat_data = file.read()

    total_characters = len(chat_data)
    chat_lines = chat_data.split('\n')
    total_lines = len(chat_lines)

    parsed_messages_list = []
    system_notifications_count = 0

    for line in chat_lines:
        if not line.strip():
            continue
        match = re.match(MESSAGE_PATTERN, line)
        if match:
            date = match.group(1)
            time = match.group(2).replace("\u202f", " ")
            body = line[match.end():]
            if ":" in body:
                sender, message = body.split(":", 1)
                sender = sender.strip()
                message = message.strip()
                parsed_messages_list.append({
                    "date": date,
                    "time": time,
                    "sender": sender,
                    "message": message
                })
            else:
                system_notifications_count += 1
        else:
            if parsed_messages_list:
                last_message = parsed_messages_list[-1]
                last_message["message"] = last_message["message"] + "\n" + line.strip()

    media_count = 0
    deleted_count = 0
    emoji_count = 0
    all_senders = []
    all_dates = []
    all_words = []
    total_text_characters = 0
    text_messages_count = 0
    emoji_list_all = []
    hour_counts = Counter()
    longest_messages = []

    for msg in parsed_messages_list:
        text = msg["message"]
        all_senders.append(msg["sender"])
        all_dates.append(msg["date"])

        hour = parse_time_to_hour(msg["time"])
        msg["hour"] = hour
        if hour is not None:
            hour_counts[hour] += 1

        if "<Media omitted>" in text or "omitted" in text.lower():
            media_count += 1
            msg["type"] = "media"
            continue

        if any(p in text.lower() for p in DELETED_PATTERNS):
            deleted_count += 1
            msg["type"] = "deleted"
            continue

        msg["type"] = "text"

        emojis_found = EMOJI_PATTERN.findall(text)
        emoji_count += len(emojis_found)
        emoji_list_all.extend(emojis_found)

        text_messages_count += 1
        total_text_characters += len(text)
        msg["length"] = len(text)

        longest_messages.append((len(text), msg["sender"], msg["date"], msg["time"], text))

        cleaned_message_text = clean_text(text)
        words = cleaned_message_text.split()
        filtered_words = [w for w in words if w not in STOPWORDS and len(w) > 2]
        msg["words"] = words
        all_words.extend(filtered_words)

    sender_counter = Counter(all_senders)
    date_counter = Counter(all_dates)
    word_counter = Counter(all_words)
    emoji_counter = Counter(emoji_list_all)

    total_msgs = len(parsed_messages_list)
    avg_message_length = total_text_characters / text_messages_count if text_messages_count > 0 else 0
    avg_words_per_message = (
        sum(len(m.get("words", [])) for m in parsed_messages_list if m.get("type") == "text")
        / text_messages_count if text_messages_count > 0 else 0
    )
    media_percentage = (media_count / total_msgs) * 100 if total_msgs > 0 else 0
    deleted_percentage = (deleted_count / total_msgs) * 100 if total_msgs > 0 else 0
    avg_messages_per_user = total_msgs / len(sender_counter) if sender_counter else 0

    top_user = sender_counter.most_common(1)[0][0] if sender_counter else "Unknown"
    top_user_count = sender_counter.most_common(1)[0][1] if sender_counter else 0
    top_word = word_counter.most_common(1)[0][0] if word_counter else "None"
    busiest_day = date_counter.most_common(1)[0][0] if date_counter else "Unknown"
    busiest_day_count = date_counter.most_common(1)[0][1] if date_counter else 0
    top_emoji = emoji_counter.most_common(1)[0][0] if emoji_counter else None

    longest_messages.sort(key=lambda x: x[0], reverse=True)
    top_longest_messages = longest_messages[:5]

    # Date range safely
    parsed_dates = []
    for d in date_counter.keys():
        try:
            parsed_dates.append(datetime.strptime(d, DATE_FMT))
        except ValueError:
            pass
    parsed_dates.sort()
    date_start = parsed_dates[0] if parsed_dates else None
    date_end = parsed_dates[-1] if parsed_dates else None
    span_days = max((date_end - date_start).days + 1 if date_start and date_end else 1, 1)

    busiest_day_media = sum(
        1 for m in parsed_messages_list if m["date"] == busiest_day and m.get("type") == "media"
    )
    busiest_day_participants = len({
        m["sender"] for m in parsed_messages_list if m["date"] == busiest_day
    })

    health = compute_chat_health_score(
        sender_counter=sender_counter,
        total_msgs=total_msgs,
        deleted_percentage=deleted_percentage,
        media_percentage=media_percentage,
        date_counter=date_counter,
        span_days=span_days,
    )

    report_lines = build_executive_report(
        date_start=date_start,
        date_end=date_end,
        span_days=span_days,
        total_msgs=total_msgs,
        sender_counter=sender_counter,
        top_user=top_user,
        top_user_count=top_user_count,
        busiest_day=busiest_day,
        busiest_day_count=busiest_day_count,
        media_percentage=media_percentage,
        deleted_percentage=deleted_percentage,
        date_counter=date_counter,
    )

    return {
        "total_characters": total_characters,
        "total_lines": total_lines,
        "parsed_messages_list": parsed_messages_list,
        "system_notifications_count": system_notifications_count,
        "media_count": media_count,
        "deleted_count": deleted_count,
        "deleted_percentage": deleted_percentage,
        "emoji_count": emoji_count,
        "emoji_counter": emoji_counter,
        "top_emoji": top_emoji,
        "total_text_characters": total_text_characters,
        "text_messages_count": text_messages_count,
        "sender_counter": sender_counter,
        "date_counter": date_counter,
        "word_counter": word_counter,
        "hour_counts": hour_counts,
        "total_msgs": total_msgs,
        "avg_message_length": avg_message_length,
        "avg_words_per_message": avg_words_per_message,
        "avg_messages_per_user": avg_messages_per_user,
        "media_percentage": media_percentage,
        "top_user": top_user,
        "top_user_count": top_user_count,
        "top_word": top_word,
        "busiest_day": busiest_day,
        "busiest_day_count": busiest_day_count,
        "busiest_day_media": busiest_day_media,
        "busiest_day_participants": busiest_day_participants,
        "top_longest_messages": top_longest_messages,
        "date_start": date_start,
        "date_end": date_end,
        "span_days": span_days,
        "health_score": health["score"],
        "health_label": health["label"],
        "health_breakdown": health["breakdown"],
        "report_lines": report_lines,
    }

def compute_chat_health_score(sender_counter, total_msgs, deleted_percentage,
                               media_percentage, date_counter, span_days):
    if total_msgs == 0 or not sender_counter:
        return {"score": 0, "label": "🔴 No Data", "breakdown": {}}

    top_share = sender_counter.most_common(1)[0][1] / total_msgs
    if top_share <= 0.30: balance_score = 25
    elif top_share >= 0.70: balance_score = 5
    else: balance_score = 25 - ((top_share - 0.30) / 0.40) * 20

    if deleted_percentage <= 1: deleted_score = 25
    elif deleted_percentage >= 10: deleted_score = 5
    else: deleted_score = 25 - ((deleted_percentage - 1) / 9) * 20

    if 5 <= media_percentage <= 30: media_score = 25
    elif media_percentage < 5: media_score = 15 + (media_percentage / 5) * 10
    else:
        excess = min(media_percentage - 30, 40)
        media_score = max(25 - (excess / 40) * 20, 5)

    active_days = len(date_counter)
    consistency_ratio = min(active_days / span_days, 1.0) if span_days > 0 else 0
    consistency_score = consistency_ratio * 25

    total_score = round(balance_score + deleted_score + media_score + consistency_score)
    total_score = max(0, min(100, total_score))

    if total_score >= 80: label = "🟢 Excellent"
    elif total_score >= 55: label = "🟡 Moderate"
    else: label = "🔴 Needs Attention"

    return {
        "score": total_score,
        "label": label,
        "breakdown": {
            "Participation balance": round(balance_score),
            "Deleted messages": round(deleted_score),
            "Media ratio": round(media_score),
            "Activity consistency": round(consistency_score),
        },
    }

def build_executive_report(date_start, date_end, span_days, total_msgs,
                            sender_counter, top_user, top_user_count,
                            busiest_day, busiest_day_count, media_percentage,
                            deleted_percentage, date_counter):
    lines = []
    if date_start and date_end:
        date_range = f"{date_start.strftime('%d %B %Y')} and {date_end.strftime('%d %B %Y')}"
        lines.append(f"Between {date_range}, the group exchanged {total_msgs:,} messages involving {len(sender_counter)} active members over {span_days} days.")
    else:
        lines.append(f"The WhatsApp group exchanged {total_msgs:,} messages involving {len(sender_counter)} active participants.")

    if sender_counter and total_msgs:
        top_share = (top_user_count / total_msgs) * 100
        lines.append(f"Primary core voice verified: **{top_user}** acts as a main driver, contributing {top_share:.1f}% of messages.")

    if busiest_day and busiest_day != "Unknown":
        try: busiest_day_fmt = datetime.strptime(busiest_day, DATE_FMT).strftime("%d %B %Y")
        except ValueError: busiest_day_fmt = busiest_day
        lines.append(f"The highest traffic volume spike occurred on {busiest_day_fmt} with {busiest_day_count} instances.")

    active_days = len(date_counter)
    consistency_ratio = (active_days / span_days * 100) if span_days else 0
    if consistency_ratio >= 70: consistency_phrase = "consistent engagement"
    elif consistency_ratio >= 40: consistency_phrase = "moderately regular activity"
    else: consistency_phrase = "sporadic patterns concentrated around specific bursts"

    closing = f"Overall, the group profile marks {consistency_phrase} with interactions revolving around a small core group."
    if deleted_percentage >= 5: closing += f" Record tracking notices up to {deleted_percentage:.1f}% transcript deletions."
    lines.append(closing)
    return lines

def get_user_profile(data, username):
    messages = [m for m in data["parsed_messages_list"] if m["sender"] == username]
    text_msgs = [m for m in messages if m.get("type") == "text"]
    media_msgs = [m for m in messages if m.get("type") == "media"]
    deleted_msgs = [m for m in messages if m.get("type") == "deleted"]

    word_counter = Counter()
    total_chars = 0
    total_words = 0
    for m in text_msgs:
        for w in m.get("words", []):
            if w not in STOPWORDS and len(w) > 2:
                word_counter[w] += 1
        total_chars += m.get("length", 0)
        total_words += len(m.get("words", []))

    day_counter = Counter(m["date"] for m in messages)
    most_active_day = day_counter.most_common(1)[0] if day_counter else ("—", 0)
    most_used_word = word_counter.most_common(1)[0][0] if word_counter else "—"

    return {
        "username": username,
        "messages_sent": len(messages),
        "text_count": len(text_msgs),
        "media_count": len(media_msgs),
        "deleted_count": len(deleted_msgs),
        "words_used": total_words,
        "avg_message_length": (total_chars / len(text_msgs)) if text_msgs else 0,
        "most_used_word": most_used_word,
        "top_words": word_counter.most_common(8),
        "most_active_day": most_active_day[0],
        "most_active_day_count": most_active_day[1],
    }

def search_messages(data, keyword, case_sensitive=False):
    if not keyword: return []
    results = []
    needle = keyword if case_sensitive else keyword.lower()
    for m in data["parsed_messages_list"]:
        if m.get("type") != "text": continue
        haystack = m["message"] if case_sensitive else m["message"].lower()
        if needle in haystack: results.append(m)
    return results

def main():
    print("WhatsApp Chat Intelligence - Full Pipeline & Pro Analytics")
    print("==================================================")
    # Default file configured to read 'chat.txt' inside the active folder path
    file_path = "chat.txt"

    try:
        data = parse_chat(file_path)
        print("Success: Raw chat data file loaded successfully.")
        print(f"Total Characters Found         : {data['total_characters']:,}")
        print(f"Total Lines in Text Document   : {data['total_lines']:,}")
        print("✔ Data Pipeline Extraction Phase Complete!")
        print("----------------------------------------")
        print(f"Total Unique Filtered Messages : {len(data['parsed_messages_list']):,}")
        print(f"System Alerts / Meta Ignored   : {data['system_notifications_count']}")
        print("----------------------------------------")

        print("📊 PHASE 5: GENERAL CHAT STATISTICS:")
        print(f" • Total Active Group Members : {len(data['sender_counter'])}")
        print(f" • Shared Multimedia Files    : {data['media_count']} ({data['media_percentage']:.1f}%)")
        print(f" • Captured Active Emojis      : {data['emoji_count']} 🔥")
        print(f" • Total Deleted Records      : {data['deleted_count']} ({data['deleted_percentage']:.1f}%)")
        print("----------------------------------------")

        print("👑 TOP 5 MOST ACTIVE MEMBERS:")
        for name, count in data['sender_counter'].most_common(5):
            print(f"   - {name}: {count} messages")
        print("----------------------------------------")

        print("📅 TOP 3 TRAFFIC VOLUME DAYS:")
        for dt, count in data['date_counter'].most_common(3):
            print(f"   - Date {dt}: {count} messages")
        print("----------------------------------------")

        print("🗝️ TOP 10 FREQUENTLY USED KEYWORDS:")
        for word, count in data['word_counter'].most_common(10):
            print(f"   - {word}: {count} times")
        print("----------------------------------------")

        print(f"⭐ CHAT HEALTH INDEX SCORE: {data['health_score']}/100  ({data['health_label']})")
        for k, v in data['health_breakdown'].items():
            print(f"   - {k}: {v}/25")
        print("----------------------------------------")

        print("📝 SYSTEM SUMMARY REPORT:")
        for line in data['report_lines']:
            print(f" • {line}")
        print("==================================================")
    except FileNotFoundError:
        print(f"Error: The file '{file_path}' was not found in this folder. Make sure your chat file is named exactly 'chat.txt'")

if __name__ == "__main__":
    main()