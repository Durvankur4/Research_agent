# LangGraph research agent: 
one question. It searches the internet for one question, gathers information, and makes a decision based on the gathered information if they pass the threshold, it gives us the response using a free, open router LLM. 

![plan png](plan.png)

## Stack :
- Python 3.11+, langgraph, langchain-core, langchain-openrouter, ddgs, pydantic, python-dotenv.
- Model: ChatOpenRouter with OPENROUTER_MODEL defaulting to openrouter/free and temperature=0. Key in OPENROUTER_API_KEY.
- Search: a short wrapper around the ddgs package (DDGS().text(...)), returning title, href, and body. langchain-community was sunset in 2026, so this project does not depend on DuckDuckGoSearchRun.
- Structured model output: ask for JSON and parse it with Pydantic. Free models often fail tool-calling. One retry on a bad JSON response, then treat that hit as relevance 0.