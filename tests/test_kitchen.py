"""
Automated Test Suite for Smart Kitchen Shopping List
Explicitly implements and verifies Table IX Sample Test Cases (TC1 to TC10)
from Arnav's MCA Minor Project Synopsis Report.
"""

import os
import tempfile
import pytest
from database import init_db, get_connection
from kitchen_service import KitchenService

@pytest.fixture
def temp_service():
    """Provides an isolated KitchenService backed by a temporary SQLite database."""
    fd, temp_db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    init_db(temp_db_path)
    service = KitchenService(db_path=temp_db_path)
    
    yield service
    
    if os.path.exists(temp_db_path):
        os.remove(temp_db_path)

class TestSynopsisTableIX:
    """Tests directly matching Table IX Sample Test Cases."""

    def test_tc1_user_opens_bot(self, temp_service):
        """TC1: User opens the bot -> Item buttons are shown with Stocked status."""
        chat_id = "test_tc1"
        items = temp_service.get_all_items(chat_id)
        
        assert len(items) >= 10, "Default regular items should be initialized"
        item_names = [i["item_name"] for i in items]
        assert "Milk" in item_names
        assert "Eggs" in item_names
        assert "Rice" in item_names
        assert all(i["status"] == "Stocked" for i in items)

    def test_tc2_user_taps_milk_and_selects_low(self, temp_service):
        """TC2: User taps Milk and selects Low -> Milk is marked Low and appears in the shopping list."""
        chat_id = "test_tc2"
        ok, msg = temp_service.update_item_status(chat_id, "Milk", "Low")
        assert ok is True
        
        milk = temp_service.get_item(chat_id, "Milk")
        assert milk is not None
        assert milk["status"] == "Low"
        
        shopping_list = temp_service.get_shopping_list(chat_id)
        assert any(i["item_name"] == "Milk" and i["status"] == "Low" for i in shopping_list)

    def test_tc3_user_taps_rice_and_selects_out(self, temp_service):
        """TC3: User taps Rice and selects Out -> Rice is marked Out and appears in the shopping list."""
        chat_id = "test_tc3"
        ok, msg = temp_service.update_item_status(chat_id, "Rice", "Out")
        assert ok is True
        
        rice = temp_service.get_item(chat_id, "Rice")
        assert rice is not None
        assert rice["status"] == "Out"
        
        shopping_list = temp_service.get_shopping_list(chat_id)
        assert any(i["item_name"] == "Rice" and i["status"] == "Out" for i in shopping_list)

    def test_tc4_user_types_add_ginger(self, temp_service):
        """TC4: User types 'add ginger' -> Ginger is added to the shopping list."""
        chat_id = "test_tc4"
        ok, msg = temp_service.add_quick_item(chat_id, "ginger", status="Out")
        assert ok is True
        
        ginger = temp_service.get_item(chat_id, "ginger")
        assert ginger is not None
        assert ginger["is_one_off"] == 1
        assert ginger["status"] == "Out"
        
        shopping_list = temp_service.get_shopping_list(chat_id)
        assert any(i["item_name"].lower() == "ginger" for i in shopping_list)

    def test_tc5_user_views_the_list(self, temp_service):
        """TC5: User views the list -> All items that are Low or Out are shown."""
        chat_id = "test_tc5"
        temp_service.update_item_status(chat_id, "Milk", "Low")
        temp_service.update_item_status(chat_id, "Rice", "Out")
        temp_service.add_quick_item(chat_id, "ginger", status="Out")
        
        shopping_list = temp_service.get_shopping_list(chat_id)
        names = {i["item_name"].lower() for i in shopping_list}
        
        assert "milk" in names
        assert "rice" in names
        assert "ginger" in names
        assert "eggs" not in names, "Stocked items must not appear in shopping list"

    def test_tc6_user_taps_bought_for_milk(self, temp_service):
        """TC6: User taps 'Bought' for Milk -> Milk returns to Stocked and leaves the list."""
        chat_id = "test_tc6"
        temp_service.update_item_status(chat_id, "Milk", "Low")
        assert any(i["item_name"] == "Milk" for i in temp_service.get_shopping_list(chat_id))
        
        ok, msg = temp_service.mark_bought(chat_id, "Milk")
        assert ok is True
        
        milk = temp_service.get_item(chat_id, "Milk")
        assert milk["status"] == "Stocked"
        assert not any(i["item_name"] == "Milk" for i in temp_service.get_shopping_list(chat_id))

    def test_tc7_user_taps_bought_everything(self, temp_service):
        """TC7: User taps 'Bought everything' -> All items return to Stocked."""
        chat_id = "test_tc7"
        temp_service.update_item_status(chat_id, "Milk", "Low")
        temp_service.update_item_status(chat_id, "Rice", "Out")
        temp_service.add_quick_item(chat_id, "ginger", status="Out")
        
        assert len(temp_service.get_shopping_list(chat_id)) == 3
        
        ok, msg, count = temp_service.mark_bought_everything(chat_id)
        assert ok is True
        assert count == 3
        
        remaining = temp_service.get_shopping_list(chat_id)
        assert len(remaining) == 0, "Shopping list must be empty after Bought Everything"
        
        assert temp_service.get_item(chat_id, "Milk")["status"] == "Stocked"
        assert temp_service.get_item(chat_id, "Rice")["status"] == "Stocked"
        assert temp_service.get_item(chat_id, "ginger") is None, "One-off item should be cleared after purchase"

    def test_tc8_weekly_reminder_time_is_reached(self, temp_service):
        """TC8: Weekly reminder time is reached -> The current list is sent to the chat."""
        chat_id = "test_tc8"
        temp_service.update_item_status(chat_id, "Tea", "Low")
        temp_service.update_item_status(chat_id, "Eggs", "Out")
        
        reminder_text = temp_service.format_shopping_list_text(chat_id)
        assert "Tea" in reminder_text
        assert "Eggs" in reminder_text
        assert "OUT OF STOCK" in reminder_text
        assert "RUNNING LOW" in reminder_text

    def test_tc9_second_family_member_joins_chat(self, temp_service):
        """TC9: A second family member joins the chat -> The member sees and can update the same list."""
        shared_family_chat = "family_group_101"
        
        # Family member 1 updates Milk to Low
        temp_service.update_item_status(shared_family_chat, "Milk", "Low")
        
        # Family member 2 opens bot in the same chat
        member2_service = KitchenService(db_path=temp_service.db_path)
        member2_list = member2_service.get_shopping_list(shared_family_chat)
        assert any(i["item_name"] == "Milk" for i in member2_list)
        
        # Family member 2 adds quick item
        member2_service.add_quick_item(shared_family_chat, "Tomatoes")
        
        # Family member 1 reads shared list
        member1_list = temp_service.get_shopping_list(shared_family_chat)
        names = {i["item_name"].lower() for i in member1_list}
        assert "milk" in names
        assert "tomatoes" in names

    def test_tc10_bot_is_restarted(self, temp_service):
        """TC10: The bot is restarted -> Item statuses and reminder schedule are retained."""
        chat_id = "test_tc10"
        temp_service.update_item_status(chat_id, "Sugar", "Low")
        temp_service.update_chat_settings(chat_id, reminder_enabled=True, reminder_day="Saturday", reminder_time="10:00")
        
        # Simulate bot shutdown and restart by instantiating new service pointing to same DB
        restarted_service = KitchenService(db_path=temp_service.db_path)
        sugar = restarted_service.get_item(chat_id, "Sugar")
        assert sugar["status"] == "Low"
        
        settings = restarted_service.get_chat_settings(chat_id)
        assert settings["reminder_day"] == "Saturday"
        assert settings["reminder_time"] == "10:00"

class TestAdditionalRequirements:
    """Tests for FR11 (metadata storage), FR12 (adjustable item list), and edge cases."""

    def test_fr11_metadata_stored(self, temp_service):
        """FR11: System stores item name, status, and last-updated date."""
        chat_id = "test_fr11"
        temp_service.update_item_status(chat_id, "Oil", "Low")
        item = temp_service.get_item(chat_id, "Oil")
        assert item["item_name"] == "Oil"
        assert item["status"] == "Low"
        assert len(item["last_updated"]) > 0

    def test_fr12_adjustable_item_list(self, temp_service):
        """FR12: Item list can be adjusted after real household use."""
        chat_id = "test_fr12"
        # Add new regular item
        ok, msg = temp_service.add_regular_item(chat_id, "Oat Milk")
        assert ok is True
        item = temp_service.get_item(chat_id, "Oat Milk")
        assert item is not None
        assert item["is_one_off"] == 0

        # Remove item
        ok2, msg2 = temp_service.remove_item(chat_id, "Oat Milk")
        assert ok2 is True
        assert temp_service.get_item(chat_id, "Oat Milk") is None

    def test_voice_commands_short_inputs(self, temp_service):
        """Verifies short voice commands from PC mic to add, buy, clear, and list cart items."""
        chat_id = "test_voice"

        # 1. Direct item name adds item to cart as Out
        res1 = temp_service.process_voice_command(chat_id, "Milk")
        assert res1["success"] is True
        assert res1["action"] == "add"
        assert res1["item_name"].lower() == "milk"
        item = temp_service.get_item(chat_id, "Milk")
        assert item["status"] == "Out"

        # 2. Add with punctuation from speech recognition (e.g. "add ginger.")
        res2 = temp_service.process_voice_command(chat_id, "add ginger.")
        assert res2["success"] is True
        assert res2["action"] == "add"
        assert res2["item_name"].lower() == "ginger"

        # 3. Buy prefix
        res3 = temp_service.process_voice_command(chat_id, "buy 2 apples")
        assert res3["success"] is True
        assert res3["action"] == "add"

        # 4. View Cart
        res4 = temp_service.process_voice_command(chat_id, "cart")
        assert res4["success"] is True
        assert res4["action"] == "list"
        assert res4["shopping_count"] >= 3

        # 5. Mark bought
        res5 = temp_service.process_voice_command(chat_id, "bought milk")
        assert res5["success"] is True
        assert res5["action"] == "bought"
        item_milk = temp_service.get_item(chat_id, "Milk")
        assert item_milk["status"] == "Stocked"

        # 6. Bulk clear / bought all
        res6 = temp_service.process_voice_command(chat_id, "bought all")
        assert res6["success"] is True
        assert res6["action"] == "bought_all"
        assert len(temp_service.get_shopping_list(chat_id)) == 0

        # 7. Voice help guide
        res7 = temp_service.process_voice_command(chat_id, "voice help")
        assert res7["success"] is True
        assert res7["action"] == "help"

        # 8. Conversational filler stripped
        res8 = temp_service.process_voice_command(chat_id, "please add cheese")
        assert res8["success"] is True
        assert res8["item_name"].lower() == "cheese"

