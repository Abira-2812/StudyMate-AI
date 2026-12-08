
from agents import function_tool
from ddgs import DDGS


@function_tool
def web_search(query: str) -> str:
    """
    Search the web for information about a given topic.
    """

    print(f"[WEB SEARCH] Searching for: {query}")

    try:
        results = DDGS().text(
            query,
            max_results=5
        )

        if not results:
            return "No search results found."

        output = []

        for index, result in enumerate(results, start=1):
            title = result.get("title", "No title")
            body = result.get("body", "No description")
            date = result.get("date", "Date not available")
            url = result.get("href", "No URL")

            output.append(
              f"{index}. {title}\n"
              f"Date: {date}\n"
              f"Description: {body}\n"
              f"URL: {url}"
            )
            

        return "\n\n".join(output)

    except Exception as e:
        return f"Web search error: {str(e)}"
