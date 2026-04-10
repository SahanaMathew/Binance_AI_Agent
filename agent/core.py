"""Core agent orchestrator using Groq with function-calling."""

import os
import re
import json
from groq import Groq, BadRequestError
from dotenv import load_dotenv

from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DECLARATIONS, execute_tool

load_dotenv()


def _build_groq_tools() -> list[dict]:
    """Convert our tool declarations to OpenAI-compatible format for Groq."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["parameters"],
            },
        }
        for t in TOOL_DECLARATIONS
    ]


def _parse_failed_tool_call(error_msg: str) -> tuple[str, dict] | None:
    """Parse a failed tool call from Groq's error message.

    Groq sometimes returns the tool call in a raw format like:
    <function=get_price{"symbol": "BTC"}</function>
    """
    match = re.search(r'<function=(\w+)(.*?)</function>', error_msg)
    if match:
        name = match.group(1)
        args_str = match.group(2)
        try:
            args = json.loads(args_str)
            return name, args
        except json.JSONDecodeError:
            pass
    return None


class BinanceIQAgent:
    """Main agent that orchestrates Groq (Llama 3.3 70B) + Binance tools."""

    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY not found. Get a free key at https://console.groq.com/keys "
                "and add it to your .env file."
            )

        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
        self.tools = _build_groq_tools()
        self.messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self.history_log = []

    def query(self, user_message: str) -> str:
        """Send a message to the agent and get a response.

        The agent may call tools (Binance API, technical analysis) as needed,
        then synthesize a final response.

        Args:
            user_message: Natural language query about crypto markets.

        Returns:
            Agent's text response with analysis.
        """
        self.messages.append({"role": "user", "content": user_message})

        max_iterations = 10
        iteration = 0
        message = None

        while iteration < max_iterations:
            iteration += 1

            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=self.messages,
                    tools=self.tools,
                    tool_choice="auto",
                    max_tokens=4096,
                )
                message = response.choices[0].message

            except BadRequestError as e:
                # Groq sometimes fails on tool_use but gives us the tool call
                # in the error message — parse and execute it manually
                error_str = str(e)
                parsed = _parse_failed_tool_call(error_str)
                if parsed:
                    tool_name, tool_args = parsed
                    self.history_log.append({
                        "type": "tool_call",
                        "tool": tool_name,
                        "args": tool_args,
                    })
                    result_str = execute_tool(tool_name, tool_args)
                    self.history_log.append({
                        "type": "tool_result",
                        "tool": tool_name,
                        "result_preview": result_str[:200],
                    })

                    # Ask the model to respond with tool data injected
                    self.messages.append({
                        "role": "assistant",
                        "content": f"I called {tool_name} and got this data: {result_str[:3000]}"
                    })
                    # Get final response without tools to avoid loop
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=self.messages,
                        max_tokens=4096,
                    )
                    message = response.choices[0].message
                    self.messages.append({"role": "assistant", "content": message.content})
                    break
                else:
                    raise

            # Append assistant message
            self.messages.append(message)

            # If no tool calls, we're done
            if not message.tool_calls:
                break

            # Execute all tool calls
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                self.history_log.append({
                    "type": "tool_call",
                    "tool": tool_name,
                    "args": tool_args,
                })

                result_str = execute_tool(tool_name, tool_args)

                self.history_log.append({
                    "type": "tool_result",
                    "tool": tool_name,
                    "result_preview": result_str[:200],
                })

                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_str,
                })

        final_response = (message.content if message else None) or "I couldn't generate a response. Please try again."

        self.history_log.append({
            "type": "response",
            "text": final_response[:500],
        })

        return final_response

    def get_tool_calls_count(self) -> int:
        """Get the number of tool calls made in this session."""
        return sum(1 for h in self.history_log if h["type"] == "tool_call")

    def reset(self):
        """Reset conversation history."""
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.history_log = []
