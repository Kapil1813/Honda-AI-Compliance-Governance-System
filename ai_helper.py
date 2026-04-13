from openai import OpenAI

client = OpenAI()

def ask_ai(user_input, df, issues):
    context = f"""
    You are a data compliance assistant.

    Dataset size: {len(df)}
    Issues found: {len(issues)}

    Key risks:
    - Excessive data collection
    - Consent imbalance
    - Third-party sharing risks

    Explain in simple business language.
    """

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": context},
            {"role": "user", "content": user_input}
        ]
    )

    return response.choices[0].message.content