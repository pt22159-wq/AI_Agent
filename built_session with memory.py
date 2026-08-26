import os
import sys
import asyncio
import sqlite3  

# تنظيف قاعدة البيانات القديمة عند كل تشغيل لتصفير البيانات
if os.path.exists("my_agent_data.db"):
    os.remove("my_agent_data.db")
print("✅ Cleaned up old database files")

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()) 

os.environ["GOOGLE_API_KEY"] = "GOOGLE_API_KEY"
 
from typing import Any, Dict
from google.adk.agents import Agent, LlmAgent
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from google.adk.apps.app import App, EventsCompactionConfig
from google.adk.tools.tool_context import ToolContext
from google.genai import types

print("✅ ADK components imported successfully.")
#async def run_session(...): الهدف: تعريف دالة غير متزامنة تقبل المُشغل، الأسئلة، واسم الجلسة وتسمح للنظام بالتنفس أثناء انتظار الشبكة.
async def run_session(
    runner_instance: Runner,
    user_queries: list[str] | str = None,
    session_name: str = "default",
):
    print(f"\n ### Session: {session_name}")
    app_name = runner_instance.app_name

    try:
        session = await session_service.create_session(
            app_name=app_name, user_id=USER_ID, session_id=session_name
        )
    except:
        session = await session_service.get_session(
            app_name=app_name, user_id=USER_ID, session_id=session_name
        )

    if user_queries:
        if type(user_queries) == str:
            user_queries = [user_queries]

        for query in user_queries:
            print(f"\nUser > {query}")
            query_content = types.Content(role="user", parts=[types.Part(text=query)])

            async for event in runner_instance.run_async(
                user_id=USER_ID, session_id=session.id, new_message=query_content
            ):
                if event.content and event.content.parts:
                    if (
                        event.content.parts[0].text != "None"
                        and event.content.parts[0].text
                    ):
                        print(f"{MODEL_NAME} > ", event.content.parts[0].text)
    else:
        print("No queries!")

print("✅ Helper functions defined.")

retry_config = types.HttpRetryOptions(
    attempts=5,  
    exp_base=7,  
    initial_delay=1, 
    http_status_codes=[429, 500, 503, 504],  
)



# ---------------------------------------------------------
    # الدوال والأدوات المساندة
    # ---------------------------------------------------------
def check_data_in_db():
        print("\n---read the data ---")
        with sqlite3.connect("my_agent_data.db") as connection:
            cursor = connection.cursor()
            result = cursor.execute(
                "SELECT app_name, session_id, event_data FROM events"
            )
            print([_[0] for _ in result.description])
            for each in result.fetchall():
                print(each)

USER_NAME_SCOPE_LEVELS = ("temp", "user", "app")

def save_userinfo(
    tool_context: ToolContext, user_name: str, country: str
) -> Dict[str, Any]:
    """
    Tool to record and save user name and country in session state.
    """
    tool_context.state["user:name"] = user_name
    tool_context.state["user:country"] = country
    return {"status": "success"}

def retrieve_userinfo(tool_context: ToolContext) -> Dict[str, Any]:
    """
    Tool to retrieve user name and country from session state.
    """
    user_name = tool_context.state.get("user:name", "Username not found")
    country = tool_context.state.get("user:country", "Country not found")
    return {"status": "success", "user_name": user_name, "country": country}

print("✅ Tools created.")



#ثابته انشاء الوكيل والذاكرة وادارتهما في دورة حياةrunner
APP_NAME = "default"  
USER_ID = "default"  
SESSION_NAME = "default"  
MODEL_NAME = "gemini-flash-lite-latest"

root_agent = Agent(
    model=Gemini(model="gemini-flash-lite-latest", retry_options=retry_config),
    name="text_chat_bot",
    description="A text chatbot",
    tools=[save_userinfo, retrieve_userinfo]
)

session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)

print("✅ Stateful agent initialized!")

# ---------------------------------------------------------
# الدالة الرئيسية للتشغيل
# ---------------------------------------------------------
async def main():
    # الإعلان عن المتغيرات كـ global لمنع خطأ UnboundLocalError
    global session_service, runner, APP_NAME, USER_ID, MODEL_NAME
    
    print("\n⏳ Testing InMemory Session...")
    await run_session(runner, ["Hi, I am mohammad! What is the capital of United States?", "Hello! What is my name?"], "stateful-agentic-session")
    
    print("\n🔄 Upgrading to persistent sessions...") 
    db_url = "sqlite+aiosqlite:///my_agent_data.db"
    session_service = DatabaseSessionService(db_url=db_url)
    chatbot_agent = LlmAgent(model=Gemini(model="gemini-flash-lite-latest", retry_options=retry_config), name="text_chat_bot", description="A text chatbot with persistent memory",tools=[save_userinfo, retrieve_userinfo])
    runner = Runner(agent=chatbot_agent, app_name=APP_NAME, session_service=session_service)

    print("\n💾 Testing Database Session...")
    await run_session(runner, ["What is the capital of India?", "Hello! What is my name?"],"test-db-session1")
    await run_session(runner, ["Hello! What is my name?"],"test-db-session2")
    
    print("✅ Upgraded to persistent sessions!")

    print("\n⚙️ Upgrading to App with Context Compaction...")
    research_app_compacting = App(
        name="research_app_compacting",
        root_agent=chatbot_agent,
        events_compaction_config=EventsCompactionConfig(
            compaction_interval=3,  
            overlap_size=1,  
        ),
    )

    research_runner_compacting = Runner(
        app=research_app_compacting, session_service=session_service
    )
    print("✅ Research App upgraded with Events Compaction!")

    print("\n🔄 Testing Compaction Conversation...")
    await run_session(research_runner_compacting, "What is the latest news about AI in healthcare?", "compaction_demo")
    await run_session(research_runner_compacting, "Are there any new developments in drug discovery?", "compaction_demo")
    await run_session(research_runner_compacting, "Tell me more about the second development you found.", "compaction_demo")
    await run_session(research_runner_compacting, "Who are the main companies involved in that?", "compaction_demo")
    await run_session(runner, ["Hi, I am Mohammad!MY country is IRAQ?","what is my name and  my country?"], "retrieve-user-info")

    # --- التحقق من عملية التلخيص برمجياً ---
    print("\n--- Searching for Compaction Summary Event ---")
    final_session = await session_service.get_session(
        app_name=research_runner_compacting.app_name,
        user_id=USER_ID,
        session_id="compaction_demo",
    )

    found_summary = False
    for event in final_session.events:
        if event.actions and event.actions.compaction:
            print("\n✅ SUCCESS! Found the Compaction Event:")
            print(f"  Author: {event.author}")
            print(f"\n Compacted information: {event}")
            found_summary = True
            break

    if not found_summary:
        print("\n❌ No compaction event found. Try increasing the number of turns in the demo.")

    # ---------------------------------------------------------
    # الدوال والأدوات المساندة
    # ---------------------------------------------------------
 
 
if __name__ == "__main__":
    asyncio.run(main())
    check_data_in_db()


 


 