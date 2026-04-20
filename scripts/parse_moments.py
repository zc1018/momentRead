#!/usr/bin/env python3
"""微信朋友圈数据解析器
从解密后的 sns.db 提取 TimelineObject XML，输出结构化 JSON。"""
import sqlite3
import xml.etree.ElementTree as ET
import json
import re
import argparse
from datetime import datetime
from collections import Counter, defaultdict


def parse_moment(xml_str):
    """解析单条朋友圈 XML"""
    try:
        root = ET.fromstring(xml_str)
        timeline = root.find('.//TimelineObject')
        if timeline is None:
            timeline = root

        create_time = int(timeline.findtext('createTime', '0') or 0)
        content_desc = (timeline.findtext('contentDesc', '') or '').strip()

        # 媒体类型
        content = timeline.find('ContentObject')
        media_type = 'text'
        media_items = []
        if content is not None:
            content_style = content.findtext('contentStyle', '')
            if content_style:
                try:
                    style_map = {1: 'text', 2: 'image', 3: 'video', 4: 'link', 5: 'music'}
                    media_type = style_map.get(int(content_style), 'other')
                except ValueError:
                    pass
            for media in content.findall('.//mediaList/media'):
                media_items.append({
                    'type': media.findtext('type', ''),
                    'url': media.findtext('url', ''),
                    'thumb': media.findtext('thumb', ''),
                    'description': media.findtext('description', '')
                })
        if media_items and media_type == 'text':
            media_type = 'image'

        # 位置
        location = timeline.find('location')
        poi_name = ''
        if location is not None:
            poi_name = location.findtext('poiName', '') or location.findtext('city', '') or ''

        return {
            'id': timeline.findtext('id', ''),
            'username': timeline.findtext('username', ''),
            'createTime': create_time,
            'contentDesc': content_desc,
            'mediaType': media_type,
            'mediaCount': len(media_items),
            'mediaItems': media_items,
            'location': poi_name.strip(),
        }
    except Exception:
        return {
            'id': '', 'username': '', 'createTime': 0, 'contentDesc': '',
            'mediaType': 'other', 'mediaCount': 0, 'mediaItems': [], 'location': ''
        }


def extract_keywords(text, word_counter):
    """提取关键词"""
    if not text:
        return
    words = re.findall(r'#([^#\s]{2,})|[\u4e00-\u9fa5]{2,}', text)
    for w in words:
        if isinstance(w, tuple):
            w = w[0] or w[1]
        if w and len(w) >= 2:
            word_counter[w] += 1


def main():
    parser = argparse.ArgumentParser(description="解析微信朋友圈数据")
    parser.add_argument("--input", "-i", required=True, help="解密后的 sns.db 路径")
    parser.add_argument("--output", "-o", required=True, help="输出 JSON 路径")
    args = parser.parse_args()

    conn = sqlite3.connect(args.input)
    c = conn.cursor()

    print("[INFO] Parsing SnsTimeLine...")
    c.execute("SELECT tid, user_name, content FROM SnsTimeLine ORDER BY tid DESC")
    moments = []
    for tid, user_name, content in c:
        parsed = parse_moment(content)
        parsed['tid'] = tid
        moments.append(parsed)

    print(f"[INFO] Parsed {len(moments)} moments")

    print("[INFO] Loading interactions...")
    c.execute("SELECT feed_id, type, from_username, from_nickname, content FROM SnsMessage_tmp3")
    interactions = defaultdict(lambda: {'likes': [], 'comments': []})
    for feed_id, typ, from_u, from_n, txt in c:
        if typ == 2:
            interactions[feed_id]['likes'].append({'username': from_u, 'nickname': from_n})
        elif typ == 1:
            interactions[feed_id]['comments'].append({
                'username': from_u, 'nickname': from_n, 'content': txt or ''
            })
    conn.close()

    for m in moments:
        inter = interactions.get(m['tid'], {'likes': [], 'comments': []})
        m['likes'] = inter['likes']
        m['comments'] = inter['comments']
        m['likeCount'] = len(inter['likes'])
        m['commentCount'] = len(inter['comments'])

    # 统计
    valid = [m for m in moments if m['createTime'] > 0]
    timestamps = [m['createTime'] for m in valid]
    dates = [datetime.fromtimestamp(ts) for ts in timestamps]

    stats = {
        'total': len(valid),
        'firstDate': min(dates).strftime('%Y-%m-%d') if dates else '',
        'lastDate': max(dates).strftime('%Y-%m-%d') if dates else '',
        'spanDays': (max(dates) - min(dates)).days + 1 if dates else 0,
    }
    stats['avgPerDay'] = round(stats['total'] / stats['spanDays'], 1) if stats['spanDays'] > 0 else 0

    date_counts = Counter(d.strftime('%Y-%m-%d') for d in dates)
    busiest_day, busiest_count = date_counts.most_common(1)[0] if date_counts else ('', 0)
    stats['busiestDay'] = busiest_day
    stats['busiestCount'] = busiest_count

    type_counts = Counter(m['mediaType'] for m in valid)
    stats['typeDistribution'] = [{'name': k, 'value': v} for k, v in type_counts.most_common()]

    month_counts = defaultdict(int)
    for d in dates:
        month_counts[d.strftime('%Y-%m')] += 1
    stats['monthlyTrend'] = [{'month': k, 'count': v} for k, v in sorted(month_counts.items())]

    year_counts = defaultdict(int)
    for d in dates:
        year_counts[d.strftime('%Y')] += 1
    stats['yearlyTrend'] = [{'year': k, 'count': v} for k, v in sorted(year_counts.items())]

    stats['topLiked'] = sorted(valid, key=lambda x: x['likeCount'], reverse=True)[:10]
    stats['topCommented'] = sorted(valid, key=lambda x: x['commentCount'], reverse=True)[:10]

    like_users = Counter()
    comment_users = Counter()
    for m in valid:
        for l in m['likes']:
            like_users[l['nickname'] or l['username']] += 1
        for c in m['comments']:
            comment_users[c['nickname'] or c['username']] += 1
    stats['topLikers'] = [{'name': k, 'value': v} for k, v in like_users.most_common(15)]
    stats['topCommenters'] = [{'name': k, 'value': v} for k, v in comment_users.most_common(15)]

    hour_counts = Counter(d.hour for d in dates)
    weekday_counts = Counter(d.weekday() for d in dates)
    weekday_hour = defaultdict(lambda: defaultdict(int))
    for d in dates:
        weekday_hour[d.weekday()][d.hour] += 1

    stats['hourDistribution'] = [{'hour': h, 'count': hour_counts.get(h, 0)} for h in range(24)]
    stats['weekdayDistribution'] = [{'day': d, 'count': weekday_counts.get(d, 0)} for d in range(7)]
    stats['weekdayHourHeatmap'] = [
        {'day': day, 'hour': hour, 'count': weekday_hour[day][hour]}
        for day in range(7) for hour in range(24)
    ]

    locations = Counter(m['location'] for m in valid if m['location'])
    stats['locationCloud'] = [{'name': k, 'value': v} for k, v in locations.most_common(30)]

    word_counter = Counter()
    for m in valid:
        extract_keywords(m['contentDesc'], word_counter)
    stats['wordCloud'] = [{'name': k, 'value': v} for k, v in word_counter.most_common(80)]

    output = {
        'items': valid,
        'stats': stats,
        'generatedAt': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"[OK] Saved to {args.output}")
    print(f"  Total: {stats['total']}, Span: {stats['spanDays']} days, Busiest: {stats['busiestDay']} ({stats['busiestCount']})")


if __name__ == '__main__':
    main()
