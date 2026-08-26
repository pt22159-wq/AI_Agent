import os
import os
import sys
import asyncio
import uuid

# ==========================================
# 1. إعدادات البيئة الأساسية
# ==========================================
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

os.environ["GOOGLE_API_KEY"] = "Google_API_KEY"  # تأكد من تعيين مفتاح Google API في البيئة

from google.genai import types
from google.adk.agents import LlmAgent 
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.tool_context import ToolContext
from google.adk.apps.app import App, ResumabilityConfig
from google.adk.tools.function_tool import FunctionTool

print("✅ ADK components imported successfully.")

# ==========================================
# 2. أداة الشحن مع منطق التوقف (Human-in-the-Loop)
# ==========================================
LARGE_ORDER_THRESHOLD = 5

def place_shipping_order(
    num_containers: int, destination: str, tool_context: ToolContext
) -> dict:
    """Places a shipping order. Requires approval if ordering more than 5 containers."""
    
    # سيناريو 1: طلب صغير (يُقبل تلقائياً)
    if num_containers <= LARGE_ORDER_THRESHOLD:
        return {
            "status": "approved",
            "order_id": f"ORD-{num_containers}-AUTO",
            "num_containers": num_containers,
            "destination": destination,
            "message": f"Order auto-approved: {num_containers} containers to {destination}",
        }

    # سيناريو 2: طلب كبير (يتوقف ويطلب الإذن)
    if not tool_context.tool_confirmation:
        tool_context.request_confirmation(
            hint=f"⚠️ Large order: {num_containers} containers to {destination}. Do you want to approve?",
            payload={"num_containers": num_containers, "destination": destination},
        )
        return {
            "status": "pending",
            "message": f"Order for {num_containers} containers requires approval",
        }

    # سيناريو 3: بعد قرار الإنسان (الاستئناف)
    if tool_context.tool_confirmation.confirmed:
        return {
            "status": "approved",
            "order_id": f"ORD-{num_containers}-HUMAN",
            "message": f"Order approved: {num_containers} containers to {destination}",
        }
    else:
        return {
            "status": "rejected",
            "message": f"Order rejected: {num_containers} containers to {destination}",
        }

# ==========================================
# 3. بناء الوكيل والتطبيق القابل للاستئناف
# ==========================================
shipping_agent = LlmAgent(
    model=Gemini(model_name="gemini-1.5-flash"),
    name="shipping_agent",
    instruction="""You are a shipping coordinator assistant. 
    1. Use the place_shipping_order tool.
    2. If the order status is 'pending', inform the user that approval is required.
    3. Keep responses concise.""",
    tools=[place_shipping_order],
)

# هنا السر: تغليف الوكيل في "تطبيق" ليتمكن من حفظ المحادثة عند التوقف
shipping_app = App(
    name="shipping_coordinator",
    root_agent=shipping_agent,
    resumability_config=ResumabilityConfig(is_resumable=True),
)

session_service = InMemorySessionService()
shipping_runner = Runner(
    app=shipping_app,
    session_service=session_service
)

# ==========================================
# 4. التشغيل والاختبار
# ==========================================

def check_for_approval(events):
    """Check if events contain an approval request.

    Returns:
        dict with approval details or None
    """
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if (
                    part.function_call
                    and part.function_call.name == "adk_request_confirmation"
                ):
                    return {
                        "approval_id": part.function_call.id,
                        "invocation_id": event.invocation_id,
                    }
    return None


def check_for_approval(events):
    """Check if events contain an approval request.

    Returns:
        dict with approval details or None
    """
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if (
                    part.function_call
                    and part.function_call.name == "adk_request_confirmation"
                ):
                    return {
                        "approval_id": part.function_call.id,
                        "invocation_id": event.invocation_id,
                    }
    return None


def print_agent_response(events):
    """Print agent's text responses from events."""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"Agent > {part.text}")


def create_approval_response(approval_info, approved):
    """Create approval response message."""
    confirmation_response = types.FunctionResponse(
        id=approval_info["approval_id"],
        name="adk_request_confirmation",
        response={"confirmed": approved},
    )
    return types.Content(
        role="user", parts=[types.Part(function_response=confirmation_response)]
    )


print("✅ Helper functions defined")


async def run_shipping_workflow(query: str):
    """Runs a shipping workflow with REAL interactive approval handling."""

    print(f"\n{'='*60}")
    print(f"User > {query}\n")
    session_id = f"order_{uuid.uuid4().hex[:8]}"

    await session_service.create_session(
        app_name="shipping_coordinator", user_id="test_user", session_id=session_id
    )

    query_content = types.Content(role="user", parts=[types.Part(text=query)])
    events = []

    # STEP 1: إرسال الطلب للوكيل
    async for event in shipping_runner.run_async(
        user_id="test_user", session_id=session_id, new_message=query_content
    ):
        events.append(event)

    # STEP 2: التحقق إذا كان الوكيل يطلب الإذن
    approval_info = check_for_approval(events)

    # STEP 3: الاستئناف بعد قرارك الحقيقي
    if approval_info:
        print(f"⏸️  [تنبيه النظام]: الوكيل متوقف وينتظر قرارك!")
        
        # هنا التغيير: جعلنا البرنامج ينتظر إدخالك من الكيبورد
        decision = input("هل توافق على هذا الطلب الكبير؟ (اكتب yes أو no): ").strip().lower()
        is_approved = decision == 'yes'
        
        print(f"\n🤔 قرارك: {'الموافقة ✅' if is_approved else 'الرفض ❌'}\n")

        async for event in shipping_runner.run_async(
            user_id="test_user",
            session_id=session_id,
            new_message=create_approval_response(approval_info, is_approved),
            invocation_id=approval_info["invocation_id"],
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        print(f"Agent > {part.text}")
    else:
        print_agent_response(events)

    print(f"{'='*60}\n")
async def main():
    await run_shipping_workflow("Ship 16 containers to Rotterdam")
if __name__ == "__main__":
    asyncio.run(main())