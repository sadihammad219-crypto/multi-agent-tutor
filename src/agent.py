
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from crewai import Agent, LLM


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "agents.yaml"

# Load environment variables
load_dotenv(BASE_DIR / ".env")


def create_llm() -> LLM:
    """Initialize the Gemini language model."""

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )

    model = os.getenv("LEO_MODEL")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY or GOOGLE_API_KEY is missing."
        )

    if not model:
        raise ValueError("LEO_MODEL is missing.")

    return LLM(
        model=model,
        api_key=api_key,
        temperature=0.3,
        timeout=120,
        max_retries=2,
    )


def load_agent_configs() -> dict:
    """Load individual agent prompts from YAML."""

    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def create_agents() -> dict[str, Agent]:
    """Create four independent CrewAI agents."""

    configs = load_agent_configs()
    llm = create_llm()

    agents = {}

    for name, config in configs.items():
        agents[name] = Agent(
            config=config,
            llm=llm,
            verbose=True,
        )

        print(f"Initialized Agent: {name}")

    return agents
