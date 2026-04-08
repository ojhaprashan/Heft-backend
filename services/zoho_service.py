"""
Zoho Inventory Service - Handles all Zoho API interactions
"""
import httpx
from os import getenv
from typing import List, Dict, Any
from utils.zoho_token_manager import get_token_manager
import traceback


class ZohoService:
    def __init__(self):
        self.token_manager = get_token_manager()
        self.organization_id = getenv("ZOHO_ORGANIZATION_ID")
        self.api_domain = getenv("ZOHO_API_DOMAIN", "https://www.zohoapis.in")
        self.api_base = f"{self.api_domain}/inventory/v1"
        
        if not self.organization_id:
            raise Exception("ZOHO_ORGANIZATION_ID is not configured in .env")
        
        print("[INFO] Zoho Service initialized - Using REAL Zoho data only")

    async def fetch_items_from_zoho(self) -> List[Dict[str, Any]]:
        """
        Fetch all items from Zoho Inventory (REAL DATA ONLY)
        Returns list of items with their details from your Zoho account
        """
        try:
            print("[INFO] Fetching REAL items from Zoho Inventory...")
            
            access_token = await self.token_manager.get_access_token()
            print(f"[INFO] Got access token: {access_token[:20]}...")
            
            headers = self.token_manager.get_headers(access_token)
            url = f"{self.api_base}/items"
            
            all_items = []
            page = 1
            max_pages = 10  # Safety limit

            async with httpx.AsyncClient(timeout=30.0) as client:
                while page <= max_pages:
                    params = {
                        "organization_id": self.organization_id,
                        "page": page,
                        "per_page": 100,
                    }
                    
                    print(f"[INFO] Fetching page {page} from Zoho...")
                    response = await client.get(url, headers=headers, params=params)
                    
                    if response.status_code != 200:
                        print(f"[ERROR] Zoho API responded with {response.status_code}: {response.text}")
                        response.raise_for_status()

                    data = response.json()
                    items = data.get("items", [])
                    print(f"[INFO] Page {page} returned {len(items)} items")

                    if not items:
                        print(f"[INFO] No more items found. Total: {len(all_items)}")
                        break

                    all_items.extend(items)
                    page += 1

            print(f"[SUCCESS] Fetched {len(all_items)} total items from Zoho")
            return all_items

        except httpx.HTTPError as e:
            error_msg = f"HTTP Error fetching items from Zoho: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error fetching items from Zoho: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise Exception(error_msg)

    async def get_item_by_zoho_id(self, item_id: str) -> Dict[str, Any]:
        """
        Fetch a specific item from Zoho by item_id
        """
        if not self.organization_id:
            raise Exception("ZOHO_ORGANIZATION_ID not configured in .env")

        try:
            access_token = await self.token_manager.get_access_token()
            headers = self.token_manager.get_headers(access_token)

            url = f"{self.api_base}/items/{item_id}"
            params = {"organization_id": self.organization_id}

            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()

                data = response.json()
                return data.get("item", {})

        except Exception as e:
            print(f"✗ Error fetching item {item_id} from Zoho: {e}")
            raise

    async def format_zoho_item(self, zoho_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format Zoho item data to match our database schema
        """
        try:
            item_id = zoho_item.get("item_id", "")
            if not item_id:
                print(f"[WARNING] Zoho item missing item_id: {zoho_item}")
                raise ValueError("Zoho item missing required field: item_id")
            
            formatted = {
                "zohoItemId": item_id,
                "name": zoho_item.get("name", "").strip(),
                "price": float(zoho_item.get("rate", 0)) if zoho_item.get("rate") else 0.0,
                "stock": int(zoho_item.get("stock_on_hand", 0)) if zoho_item.get("stock_on_hand") else 0,
                "category": (zoho_item.get("item_type", "") or "").lower(),
                "subtype": zoho_item.get("description", "").strip(),
                "brand": "HEFT",
                "zohoLastSyncedAt": None,
            }
            
            print(f"[INFO] Formatted Zoho item: {formatted['zohoItemId']} - {formatted['name']}")
            return formatted
            
        except Exception as e:
            error_msg = f"Error formatting Zoho item: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Item data: {zoho_item}")
            raise Exception(error_msg)

    async def get_zoho_customers(self) -> List[Dict[str, Any]]:
        """
        Fetch all customers from Zoho Books API
        Returns a simplified list with contact_id, contact_name, company_name, and email
        """
        if not self.organization_id:
            raise Exception("ZOHO_ORGANIZATION_ID not configured in .env")

        try:
            print("[INFO] Fetching customers from Zoho Books...")
            
            access_token = await self.token_manager.get_access_token()
            print(f"[INFO] Got access token: {access_token[:20]}...")
            
            headers = self.token_manager.get_headers(access_token)
            
            # Zoho Books API endpoint for contacts
            books_api_base = f"{self.api_domain}/books/v3"
            url = f"{books_api_base}/contacts"
            
            params = {
                "contact_type": "customer",
                "organization_id": self.organization_id,
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                print(f"[INFO] Making request to {url}")
                response = await client.get(url, headers=headers, params=params)
                
                if response.status_code != 200:
                    print(f"[ERROR] Zoho Books API responded with {response.status_code}: {response.text}")
                    response.raise_for_status()

                data = response.json()
                contacts = data.get("contacts", [])
                print(f"[INFO] Fetched {len(contacts)} customers from Zoho Books")

                # Parse and return simplified customer list
                customers = [
                    {
                        "id": c.get("contact_id"),
                        "name": c.get("contact_name"),
                        "companyName": c.get("company_name", ""),
                        "email": c.get("email", "")
                    }
                    for c in contacts
                ]
                
                print(f"[SUCCESS] Formatted {len(customers)} customers for frontend")
                return customers

        except httpx.HTTPError as e:
            error_msg = f"HTTP Error fetching customers from Zoho Books: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error fetching customers from Zoho Books: {str(e)}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            raise Exception(error_msg)

    async def create_estimate(self, quotation_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an Estimate in Zoho Books using the saved Quotation data.
        Generates a fully ITEMIZED quote with real component prices and an Assembly/Labor line.
        """
        if not self.organization_id:
            raise Exception("ZOHO_ORGANIZATION_ID not configured in .env")

        try:
            print(f"[INFO] Creating Zoho Estimate for Quotation: {quotation_data.get('id')}")
            
            access_token = await self.token_manager.get_access_token()
            headers = self.token_manager.get_headers(access_token)
            
            books_api_base = f"{self.api_domain}/books/v3"
            url = f"{books_api_base}/estimates"
            params = {"organization_id": self.organization_id}

            # ─── Build Line Items ───
            line_items = []
            for item in quotation_data.get("items", []):
                
                qty = max(1, item.get("quantity", 1))
                
                if item.get("type") == "sling":
                    sling_name = item.get("template", {}).get("label", "Wire Rope Sling")
                    rope = item.get("rope", {})
                    
                    # The total price calculated by your React app
                    frontend_total = float(item.get("totalPrice", 0))
                    bom_total = 0.0

                    # 1. THE ROPE (Real Itemized Price)
                    if rope.get("zohoItemId"):
                        num_legs = len(item.get("legs", []))
                        total_rope_qty = (item.get("effectiveLength", 0) * num_legs) * qty
                        rope_price = float(rope.get("price", 0))
                        
                        line_total = total_rope_qty * rope_price
                        bom_total += line_total
                        
                        line_items.append({
                            "item_id": rope.get("zohoItemId"),
                            "name": rope.get("name", "Wire Rope"),
                            "description": f"For {sling_name}",
                            "rate": rope_price,
                            "quantity": total_rope_qty
                        })

                    # 2. THE HARDWARE (Real Itemized Prices)
                    hardware_grouped = {}
                    
                    for leg in item.get("legs", []):
                        for side in ["top", "bottom"]:
                            end_data = leg.get(side, {})
                            
                            # Standard Fittings (Hooks, Links, Shackles)
                            for hw in end_data.get("hardware", []):
                                hw_item = hw.get("item", {})
                                if hw_item and hw_item.get("zohoItemId"):
                                    zid = hw_item.get("zohoItemId")
                                    if zid not in hardware_grouped:
                                        hardware_grouped[zid] = {"name": hw_item.get("name"), "price": float(hw_item.get("price", 0)), "count": 0}
                                    hardware_grouped[zid]["count"] += 1

                            # Ferrules
                            ferrule = end_data.get("ferrule", {})
                            if ferrule and ferrule.get("zohoItemId"):
                                zid = ferrule.get("zohoItemId")
                                if zid not in hardware_grouped:
                                    hardware_grouped[zid] = {"name": ferrule.get("name"), "price": float(ferrule.get("price", 0)), "count": 0}
                                hardware_grouped[zid]["count"] += 1
                                
                            # Sockets
                            socket = end_data.get("socket", {})
                            if socket and socket.get("zohoItemId"):
                                zid = socket.get("zohoItemId")
                                if zid not in hardware_grouped:
                                    hardware_grouped[zid] = {"name": socket.get("name"), "price": float(socket.get("price", 0)), "count": 0}
                                hardware_grouped[zid]["count"] += 1

                    # Add the grouped hardware to the Zoho payload
                    for zid, data in hardware_grouped.items():
                        hw_qty = data["count"] * qty
                        line_total = hw_qty * data["price"]
                        bom_total += line_total
                        
                        line_items.append({
                            "item_id": zid,
                            "name": data["name"],
                            "description": f"Fitting for {sling_name}",
                            "rate": data["price"],
                            "quantity": hw_qty
                        })

                    # 3. ASSEMBLY & LABOR (The Math Balancer)
                    labor_cost = frontend_total - bom_total
                    if labor_cost > 0.01:  # Only add if there is a difference
                        line_items.append({
                            "name": f"Assembly & Labor",
                            "description": f"Manufacturing and splicing for {sling_name}",
                            "rate": round(labor_cost, 2),
                            "quantity": 1
                        })
                    
                else:
                    # For standard Supply Items (Gloves, standalone hardware, etc)
                    rate = float(item.get("unitPrice", 0))
                    if rate == 0 and item.get("totalPrice"):
                        rate = round(float(item.get("totalPrice")) / qty, 2)

                    inv_item = item.get("inventoryItem", {})
                    zoho_item_id = inv_item.get("zohoItemId")
                    
                    line_item = {
                        "name": inv_item.get("name", "Supply Item"),
                        "description": inv_item.get("subtype", "").replace("_", " ").title(),
                        "rate": rate,
                        "quantity": qty
                    }
                    if zoho_item_id:
                        line_item["item_id"] = zoho_item_id
                        
                    line_items.append(line_item)

            # ─── Build Final Payload ───
            zoho_payload = {
                "customer_id": quotation_data.get("customer", {}).get("zohoCustomerId"),
                "reference_number": str(quotation_data.get("id") or quotation_data.get("_id", "")),
                "notes": quotation_data.get("customer", {}).get("notes", ""),
                "line_items": line_items
            }

            # ─── Send Request ───
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, params=params, json=zoho_payload)
                
                if response.status_code not in (200, 201):
                    print(f"[ERROR] Zoho API Error: {response.text}")
                    response.raise_for_status()

                data = response.json()
                estimate_id = data.get("estimate", {}).get("estimate_id")
                print(f"[SUCCESS] Estimate created in Zoho! ID: {estimate_id}")
                
                return data.get("estimate", {})

        except httpx.HTTPError as e:
            print(f"[ERROR] HTTP Error creating estimate: {str(e)}")
            raise Exception(f"Failed to communicate with Zoho: {str(e)}")
        except Exception as e:
            print(f"[ERROR] Unexpected error: {str(e)}")
            raise Exception(f"Failed to create Estimate: {str(e)}")