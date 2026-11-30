import requests
import json
import random
from Halan.utils import get_headers, load_accounts

def rank_score(accounts_file="accountsV2.json"):

	data = load_accounts(accounts_file)

	valid_accounts = []
	for num, token_data in data.items():
		tok = token_data.get("acctoken") if isinstance(token_data, dict) else token_data
		if tok:
			valid_accounts.append((num, tok))
	
	if not valid_accounts:
		return "لا يوجد حسابات صالحة."

	number, token = random.choice(valid_accounts)

	url = "https://api.halan.io/api/v1/game/puzzle/leaderboard"

	params = {
		'page': "1",
		'size': "5",
		'isDayBefore': "false"
	}

	headers = get_headers(token, content_type=None)

	# Get name and balance
	response_name = requests.get('https://api.halan.io/api/v1/halan-mobile/halan-hub', headers=headers)
	name = response_name.json()["data"]["userCard"]["userName"]
	balance = response_name.json()["data"]["userCard"]["services"][0]["title"]

	# Get leaderboard
	response = requests.get(url, params=params, headers=headers)
	the_people = response.json()['data']

	emojis = ["🥇", "🥈", "🥉", "🎖️", "⭐"]

	# Left aligned account info
	result = f"""
<b>📱 Account Number</b> : <code>{number}</code>
<b>👤 Name</b> : {name}
<b>💰 Balance</b> : {balance}

<b>🏆 Top Players</b>
""".strip()

	for i, person in enumerate(the_people):
		userName = person['userName']
		score = person['score']
		emoji = emojis[i] if i < len(emojis) else "🔹"
		

		result += (
			f"\n{emoji} <b>{i+1}. {userName}</b>\n"
			f"    💯 Score : <code>{score}</code>"
		)

	return result.strip()