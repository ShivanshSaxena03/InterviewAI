import asyncio
import os
import sys
import logging
from playwright.async_api import async_playwright
import httpx
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MeetingBot")

async def run_bot(meet_link: str, interview_id: str, backend_url: str):
    logger.info(f"Starting MeetingBot for interview {interview_id} on {meet_link}")
    
    async with async_playwright() as p:
        # Launch browser with options to auto-grant permissions and bypass media prompts
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                "--no-sandbox",
                "--disable-setuid-sandbox",
            ]
        )
        
        # Create browser context with audio permissions granted
        context = await browser.new_context(
            permissions=["microphone", "camera"],
            viewport={"width": 1280, "height": 720}
        )
        
        page = await context.new_page()
        
        # Helper function to send status updates back to FastAPI
        async def update_status(status_name: str):
            try:
                async with httpx.AsyncClient() as client:
                    await client.post(
                        f"{backend_url}/api/v1/interviews/{interview_id}/status",
                        json={"status": status_name}
                    )
            except Exception as e:
                logger.error(f"Failed to update status to {status_name}: {e}")

        await update_status("JOINING")
        
        try:
            # Go to Google Meet link
            logger.info(f"Navigating to {meet_link}")
            await page.goto(meet_link, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(5) # Wait for page load
            
            # Dismiss any popups or Google Sign-in banners if they exist
            # Meet links sometimes show "Mute your camera" overlay
            logger.info("Muting camera and mic using keyboard shortcuts (Ctrl+D and Ctrl+E)")
            await page.keyboard.press("Control+d") # Mute mic
            await page.keyboard.press("Control+e") # Mute camera
            await asyncio.sleep(2)

            # Check if name input field is present (for non-authenticated joiners)
            name_input_selector = "input[type='text']"
            if await page.is_visible(name_input_selector):
                logger.info("Typing Guest Name 'InterviewAI Bot'")
                await page.fill(name_input_selector, "InterviewAI Agent")
                await asyncio.sleep(1)
                
                # Look for "Ask to join" or "Join" buttons
                # Google Meet uses different labels depending on localization and permissions
                # Let's check for buttons containing 'Ask to join', 'Join now', or similar texts
                join_button_selectors = [
                    "button:has-text('Ask to join')",
                    "button:has-text('Join now')",
                    "button:has-text('Join')",
                    "button:has-text('Solicitar participar')",
                ]
                
                joined = False
                for selector in join_button_selectors:
                    if await page.is_visible(selector):
                        logger.info(f"Clicking join button: {selector}")
                        await page.click(selector)
                        joined = True
                        break
                
                if not joined:
                    # Fallback click on the button that has a text
                    logger.warning("Preferred join buttons not found, searching for any primary button...")
                    buttons = await page.query_selector_all("button")
                    for btn in buttons:
                        text = await btn.inner_text()
                        if any(kwd in text.lower() for kwd in ["ask", "join", "parti"]):
                            logger.info(f"Clicking fallback button: {text}")
                            await btn.click()
                            joined = True
                            break
            else:
                logger.info("Directly in preview screen, searching for Join button")
                await page.keyboard.press("Tab")
                # Attempt to join by clicking "Join now" directly
                await page.click("button:has-text('Join now')")
            
            await update_status("WAITING")
            logger.info("Waiting to be admitted to the meeting...")
            
            # Periodically check if we have entered the meeting (e.g. by checking if the participants icon or chat icon is visible)
            admitted = False
            for _ in range(60): # Try for 5 minutes (300 seconds)
                # Google Meet typically has specific icons in the meeting room, e.g., 'People' button (attribute jsname="v37h1d" or similar)
                # A good general indicator is checking if the name input field is gone and meeting toolbar buttons are present
                in_meeting_elements = [
                    "button[aria-label*='meeting details']",
                    "button[aria-label*='details']",
                    "button[jsname='r4nke']",  # Meeting details / controls container
                    "button[jsname='v37h1d']",  # Show everyone
                ]
                
                for el in in_meeting_elements:
                    if await page.is_visible(el):
                        admitted = True
                        break
                
                if admitted:
                    break
                await asyncio.sleep(5)
                
            if not admitted:
                logger.error("Admission timed out after 5 minutes.")
                await update_status("FAILED")
                await browser.close()
                return

            await update_status("RECORDING")
            logger.info("Successfully admitted! Starting audio recording stream.")
            
            # Inject audio interception script
            # In Meet, audio streams are bound to <audio> and <video> elements.
            # We create a Web Audio API collector that hooks onto these media elements,
            # records their audio buffers, and posts them to our WebSocket backend.
            audio_injector_script = """
            async () => {
                window.audioChunks = [];
                const ws = new WebSocket('%s'.replace('http', 'ws') + '/api/v1/interviews/%s/stream-ws');
                ws.onopen = () => console.log('WebSocket Audio Stream Connected');
                
                const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
                const destination = audioCtx.createMediaStreamDestination();
                
                // Track already hooked elements to prevent duplicates
                const hookedElements = new Set();
                
                const hookElement = (element) => {
                    if (hookedElements.has(element)) return;
                    hookedElements.add(element);
                    try {
                        const source = audioCtx.createMediaElementSource(element);
                        source.connect(audioCtx.destination); // Let it play in browser
                        source.connect(destination); // Route it to our stream
                        console.log('Successfully hooked media element:', element);
                    } catch (e) {
                        console.error('Failed to hook media element:', e);
                    }
                };

                // Monitor DOM for newly added video/audio tags (Google Meet dynamically adds WebRTC tracks)
                const observer = new MutationObserver((mutations) => {
                    document.querySelectorAll('audio, video').forEach(hookElement);
                });
                observer.observe(document.body, { childList: true, subtree: true });
                document.querySelectorAll('audio, video').forEach(hookElement);
                
                // Stream using MediaRecorder
                const mediaRecorder = new MediaRecorder(destination.stream, { mimeType: 'audio/webm' });
                mediaRecorder.ondataavailable = async (e) => {
                    if (e.data.size > 0 && ws.readyState === WebSocket.OPEN) {
                        const buffer = await e.data.arrayBuffer();
                        ws.send(buffer);
                    }
                };
                
                mediaRecorder.start(2000); // Send 2-second audio chunks
                window.stopAudioRecord = () => {
                    mediaRecorder.stop();
                    ws.close();
                };
            }
            """ % (backend_url, interview_id)
            
            await page.evaluate(audio_injector_script)
            
            # Let the bot record for the interview duration. We can monitor status.
            # We loop and check if the meeting is still active or if we have been kicked out.
            # If the recruiter changes status to COMPLETED, the bot should shut down.
            meeting_active = True
            while meeting_active:
                await asyncio.sleep(5)
                # Check status from backend. If status is PROCESSING or COMPLETED, stop.
                async with httpx.AsyncClient() as client:
                    resp = await client.get(f"{backend_url}/api/v1/interviews/{interview_id}")
                    if resp.status_code == 200:
                        db_status = resp.json().get("status")
                        if db_status in ["PROCESSING", "COMPLETED", "FAILED"]:
                            logger.info(f"Status changed to {db_status}. Stopping bot.")
                            meeting_active = False
                            
                # Check if we are still in the meeting
                in_meeting = False
                for el in ["button[jsname='v37h1d']", "button[aria-label*='details']"]:
                    if await page.is_visible(el):
                        in_meeting = True
                        break
                if not in_meeting:
                    logger.info("No longer in Google Meet room (possibly disconnected or meeting ended).")
                    meeting_active = False
            
            # Stop recording and close
            await page.evaluate("if(window.stopAudioRecord) window.stopAudioRecord();")
            await asyncio.sleep(2)
            await update_status("PROCESSING")
            
        except Exception as e:
            logger.error(f"Error occurred during bot execution: {e}")
            await update_status("FAILED")
        finally:
            await browser.close()
            logger.info("Browser closed. Bot stopped.")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python meeting_bot.py <meet_link> <interview_id> <backend_url>")
        sys.exit(1)
        
    link = sys.argv[1]
    int_id = sys.argv[2]
    url = sys.argv[3]
    
    asyncio.run(run_bot(link, int_id, url))
