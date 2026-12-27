
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Search,
  MapPin,
  ChevronDown,
  Clock3,
  Star,
  ArrowLeft,
  ShoppingBag,
  Sparkles,
  Utensils,
  Pizza,
  Sandwich,
  Soup,
  Salad,
  CakeSlice,
  IceCreamCone,
  Plus,
  Minus,
  Leaf,
  Flame,
  Loader2,
  X,
  Trash2,
  ShoppingCart,
  User,
  LogOut,
  History,
  Send,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Package,
  ArrowRight,
  Lock,
  Mail,
  Menu as MenuIcon,
  ChevronRight,
  Store,
  Check,
} from "lucide-react";

// --------------------------------------------------
// CONFIGURATION
// --------------------------------------------------

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const AVAILABLE_CITIES = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Pune",
  "Chennai",
];

const evalTokens = new Map<string, string>();
const evalTokenPromises = new Map<string, Promise<string>>();

async function generateEvalToken(city: string): Promise<string> {
  const normalizedCity = city.trim();

  if (evalTokens.has(normalizedCity)) {
    return evalTokens.get(normalizedCity)!;
  }

  if (!evalTokenPromises.has(normalizedCity)) {
    const request = fetch(`${API_URL}/api/eval/token`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        diet: "veg",
        allergens: [],
        city: normalizedCity,
        budget: 500,
      }),
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error("Unable to generate evaluation token.");
        }

        const data = await response.json();

        if (!data.token) {
          throw new Error("Evaluation token missing from response.");
        }

        evalTokens.set(normalizedCity, data.token);
        return data.token;
      })
      .catch((error) => {
        evalTokenPromises.delete(normalizedCity);
        throw error;
      });

    evalTokenPromises.set(normalizedCity, request);
  }

  return evalTokenPromises.get(normalizedCity)!;
}

// --------------------------------------------------
// TYPES
// --------------------------------------------------

type Page =
  | "home"
  | "cart"
  | "orders"
  | "genie"
  | "profile";

type Restaurant = {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  rating: number;
  is_open: boolean;
  price_band: number;
};

type Dish = {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: "veg" | "nonveg" | "egg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
};

type CartItem = {
  id: number;
  dish_id: string;
  dish_name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
};

type CartData = {
  cart_id: number;
  user_id: number;
  items: CartItem[];
  total_items: number;
  total_price: number;
};

type Order = {
  id: number;
  checkout_session_id: number;
  restaurant_id: string;
  status: string;
  total_amount: number | string;
  created_at: string;
  updated_at?: string;
  items?: Array<{
    dish_name?: string;
    quantity?: number;
    price?: number;
  }>;
};

type CheckoutPreview = {
  checkout_session_id: number;
  confirmation_id: string;
  expires_at: string;
  restaurants: Array<{
    restaurant_id?: string;
    restaurant_name?: string;
    total?: number;
    items?: unknown[];
  }>;
  restaurant_count: number;
  subtotal: string;
  delivery_fee: string;
  tax_amount: string;
  total_amount: string;
  requires_confirmation: boolean;
};

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type Category = {
  name: string;
  icon: typeof Soup;
};

const categories: Category[] = [
  { name: "Biryani", icon: Soup },
  { name: "Pizza", icon: Pizza },
  { name: "Burger", icon: Sandwich },
  { name: "South Indian", icon: Utensils },
  { name: "Chinese", icon: Soup },
  { name: "Desserts", icon: CakeSlice },
  { name: "Healthy", icon: Salad },
  { name: "Ice Cream", icon: IceCreamCone },
];

const money = (value: number | string) =>
  `₹${Number(value || 0).toFixed(2)}`;

const getErrorMessage = async (response: Response) => {
  try {
    const data = await response.json();

    return (
      data.detail ||
      data.message ||
      `Request failed with status ${response.status}`
    );
  } catch {
    return `Request failed with status ${response.status}`;
  }
};

// --------------------------------------------------
// MAIN COMPONENT
// --------------------------------------------------

export default function Home() {
  const [page, setPage] = useState<Page>("home");

  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [selectedRestaurant, setSelectedRestaurant] =
    useState<Restaurant | null>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);

  const [cart, setCart] = useState<CartData | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null);

  const [search, setSearch] = useState("");
  const [city, setCity] = useState("Chennai");
  const [category, setCategory] = useState("");

  // Location selector
  const [locationOpen, setLocationOpen] = useState(false);
  const [locationSearch, setLocationSearch] = useState("");
  const [locationSaving, setLocationSaving] = useState(false);

  const [loading, setLoading] = useState(true);
  const [menuLoading, setMenuLoading] = useState(false);
  const [cartLoading, setCartLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [cartOpen, setCartOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Authentication
  const [accessToken, setAccessToken] = useState("");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authOpen, setAuthOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [address, setAddress] = useState("");
  const [diet, setDiet] = useState("veg");

  // Checkout
  const [checkoutPreview, setCheckoutPreview] =
    useState<CheckoutPreview | null>(null);

  // Genie chat
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const chatEndRef = useRef<HTMLDivElement>(null);

  // --------------------------------------------------
  // LOCATION
  // --------------------------------------------------

  const filteredCities = AVAILABLE_CITIES.filter((item) =>
    item.toLowerCase().includes(locationSearch.trim().toLowerCase())
  );

  async function changeCity(nextCity: string) {
    if (!AVAILABLE_CITIES.includes(nextCity)) {
      return;
    }

    if (nextCity === city) {
      setLocationOpen(false);
      setMobileMenuOpen(false);
      return;
    }

    try {
      setLocationSaving(true);
      setError("");

      setCity(nextCity);

      window.localStorage.setItem("twiggy_delivery_city", nextCity);

      setSelectedRestaurant(null);
      setDishes([]);
      setSearch("");
      setCategory("");
      setCheckoutPreview(null);

      setLocationOpen(false);
      setLocationSearch("");
      setMobileMenuOpen(false);

      setNotice(`Delivery location changed to ${nextCity}.`);

      if (!accessToken) {
        await generateEvalToken(nextCity);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to change delivery location."
      );
    } finally {
      setLocationSaving(false);
    }
  }

  // --------------------------------------------------
  // AUTHENTICATION
  // --------------------------------------------------

  const authFetch = useCallback(
    async (url: string, options: RequestInit = {}) => {
      const headers = new Headers(options.headers);

      const token = accessToken || await generateEvalToken(city);

      headers.set("Authorization", `Bearer ${token}`);

      return fetch(url, {
        ...options,
        headers,
      });
    },
    [accessToken, city]
  );

  const loadCart = useCallback(async () => {
    try {
      setCartLoading(true);

      const response = await authFetch(`${API_URL}/api/cart`);

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data: CartData = await response.json();
      setCart(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load cart."
      );
    } finally {
      setCartLoading(false);
    }
  }, [authFetch]);

  const loadRestaurants = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(
        `${API_URL}/api/restaurants?city=${encodeURIComponent(city)}&limit=100`
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();
      setRestaurants(data.restaurants ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load restaurants."
      );
    } finally {
      setLoading(false);
    }
  }, [city]);

  useEffect(() => {
    loadRestaurants();
  }, [loadRestaurants]);

  useEffect(() => {
    loadCart();
  }, [loadCart]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const savedToken = window.localStorage.getItem("twiggy_access_token");
      const savedCity = window.localStorage.getItem("twiggy_delivery_city");

      if (savedToken) {
        setAccessToken(savedToken);
      }

      if (savedCity && AVAILABLE_CITIES.includes(savedCity)) {
        setCity(savedCity);
      }

      setSessionId(
        window.crypto?.randomUUID?.() ||
          `twiggy-${Date.now()}`
      );
    }
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleAuth() {
    try {
      setActionLoading(true);
      setError("");

      const endpoint =
        authMode === "login"
          ? "/api/auth/login"
          : "/api/auth/register";

      const body =
        authMode === "login"
          ? { email, password }
          : {
              email,
              password,
              full_name: fullName,
              address,
              city,
              diet,
              allergens: [],
              default_budget: 500,
            };

      const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
      });

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();

      if (authMode === "login") {
        const token = data.access_token;

        if (!token) {
          throw new Error("Access token missing from login response.");
        }

        setAccessToken(token);

        window.localStorage.setItem("twiggy_access_token", token);

        setAuthOpen(false);
        setPassword("");
        setNotice("You are now signed in.");

        loadCart();
      } else {
        setAuthMode("login");
        setPassword("");
        setNotice("Account created. Please sign in.");
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Authentication failed."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function logout() {
    setAccessToken("");

    window.localStorage.removeItem("twiggy_access_token");

    setCart(null);
    setAuthOpen(false);
    setNotice("You have been signed out.");
  }

  // --------------------------------------------------
  // RESTAURANTS AND MENUS
  // --------------------------------------------------

  async function openRestaurant(restaurant: Restaurant) {
    setSelectedRestaurant(restaurant);
    setDishes([]);
    setSearch("");
    setError("");

    try {
      setMenuLoading(true);

      const response = await authFetch(
        `${API_URL}/api/restaurants/${restaurant.id}/menu`
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();
      setDishes(data.dishes ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load menu."
      );
    } finally {
      setMenuLoading(false);
    }
  }

  function goHome() {
    setPage("home");
    setSelectedRestaurant(null);
    setSelectedOrder(null);
    setSearch("");
    setCategory("");
    setError("");
    setMobileMenuOpen(false);
    setLocationOpen(false);
  }

  const filteredRestaurants = restaurants.filter((restaurant) => {
    const matchesSearch =
      `${restaurant.name} ${restaurant.cuisine} ${restaurant.description}`
        .toLowerCase()
        .includes(search.toLowerCase());

    const matchesCategory =
      !category ||
      restaurant.cuisine.toLowerCase().includes(category.toLowerCase()) ||
      restaurant.name.toLowerCase().includes(category.toLowerCase());

    return matchesSearch && matchesCategory;
  });

  const filteredDishes = dishes.filter((dish) =>
    dish.name.toLowerCase().includes(search.toLowerCase())
  );

  // --------------------------------------------------
  // CART
  // --------------------------------------------------

  async function addToCart(dish: Dish) {
    try {
      setActionLoading(true);
      setError("");

      const response = await authFetch(`${API_URL}/api/cart/items`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          dish_id: dish.id,
          quantity: 1,
        }),
      });

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();

      setCart(data);
      setNotice(`${dish.name} added to your cart.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to add item."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function updateCartItem(itemId: number, quantity: number) {
    if (quantity < 1) {
      await removeCartItem(itemId);
      return;
    }

    try {
      setActionLoading(true);

      const response = await authFetch(
        `${API_URL}/api/cart/items/${itemId}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ quantity }),
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setCart(await response.json());
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to update quantity."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function removeCartItem(itemId: number) {
    try {
      setActionLoading(true);

      const response = await authFetch(
        `${API_URL}/api/cart/items/${itemId}`,
        {
          method: "DELETE",
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setCart(await response.json());
      setNotice("Item removed from cart.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to remove item."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function clearCart() {
    if (!window.confirm("Clear all items from your cart?")) return;

    try {
      setActionLoading(true);

      const response = await authFetch(`${API_URL}/api/cart`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setCart(await response.json());
      setNotice("Your cart is now empty.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to clear cart."
      );
    } finally {
      setActionLoading(false);
    }
  }

  // --------------------------------------------------
  // CHECKOUT
  // --------------------------------------------------

  async function previewCheckout() {
    try {
      setActionLoading(true);
      setError("");

      const response = await authFetch(
        `${API_URL}/api/checkout/preview`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({}),
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data: CheckoutPreview = await response.json();

      setCheckoutPreview(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to preview checkout."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function placeOrder() {
    if (!checkoutPreview?.confirmation_id) return;

    const confirmed = window.confirm(
      `Confirm your order for ${money(checkoutPreview.total_amount)}?`
    );

    if (!confirmed) return;

    try {
      setActionLoading(true);
      setError("");

      const response = await authFetch(
        `${API_URL}/api/checkout/place`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            confirmation_id: checkoutPreview.confirmation_id,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setCheckoutPreview(null);
      setCart(null);
      setCartOpen(false);
      setNotice("Your order has been placed successfully.");
      setPage("orders");

      await loadCart();
      await loadOrders();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to place order."
      );
    } finally {
      setActionLoading(false);
    }
  }

  // --------------------------------------------------
  // ORDERS
  // --------------------------------------------------

  async function loadOrders() {
    try {
      setActionLoading(true);

      const response = await authFetch(`${API_URL}/api/orders?limit=50`);

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();

      setOrders(data.orders ?? []);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load orders."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function openOrder(order: Order) {
    try {
      setActionLoading(true);

      const response = await authFetch(
        `${API_URL}/api/orders/${order.id}`
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setSelectedOrder(await response.json());
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load order."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function cancelOrder(orderId: number) {
    if (!window.confirm("Are you sure you want to cancel this order?")) {
      return;
    }

    try {
      setActionLoading(true);

      const response = await authFetch(
        `${API_URL}/api/orders/${orderId}/cancel`,
        {
          method: "POST",
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      setNotice("Order cancellation request completed.");
      setSelectedOrder(null);

      await loadOrders();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to cancel order."
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function openCheckoutTracking(checkoutId: number) {
    try {
      setActionLoading(true);

      const response = await authFetch(
        `${API_URL}/api/checkout/${checkoutId}`
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      const data = await response.json();

      setNotice(
        `Checkout ${data.checkout_session_id}: ${data.status}`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load tracking."
      );
    } finally {
      setActionLoading(false);
    }
  }

  // --------------------------------------------------
  // GENIE STREAMING CHAT
  // --------------------------------------------------

  async function sendChatMessage() {
    const message = chatInput.trim();

    if (!message || chatLoading) return;

    const currentSession =
      sessionId || `twiggy-${Date.now()}`;

    setChatInput("");
    setError("");

    setMessages((previous) => [
      ...previous,
      { role: "user", content: message },
      { role: "assistant", content: "" },
    ]);

    setChatLoading(true);

    try {
      const response = await authFetch(
        `${API_URL}/api/genie/chat/stream`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
          },
          body: JSON.stringify({
            message,
            session_id: currentSession,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(await getErrorMessage(response));
      }

      if (!response.body) {
        throw new Error("Streaming response is not available.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();

        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const event of events) {
          const lines = event.split("\n");

          const eventType =
            lines.find((line) => line.startsWith("event:"))?.slice(6).trim() ||
            "message";

          const dataLine = lines.find((line) =>
            line.startsWith("data:")
          );

          if (!dataLine) continue;

          const raw = dataLine.slice(5).trim();

          try {
            const data = JSON.parse(raw);

            if (eventType === "token") {
              const tokenText = data.text || "";

              setMessages((previous) => {
                const updated = [...previous];
                const last = updated[updated.length - 1];

                if (last?.role === "assistant") {
                  updated[updated.length - 1] = {
                    ...last,
                    content: last.content + tokenText,
                  };
                }

                return updated;
              });
            } else if (eventType === "done") {
              if (data.session_id) {
                setSessionId(data.session_id);
              }
            } else if (eventType === "error") {
              throw new Error(
                data.message || "Genie encountered an error."
              );
            }
          } catch (parseError) {
            if (
              parseError instanceof Error &&
              parseError.message !== "Unexpected end of JSON input"
            ) {
              if (eventType === "error") {
                throw parseError;
              }
            }
          }
        }
      }
    } catch (err) {
      const messageText =
        err instanceof Error
          ? err.message
          : "Unable to contact Genie.";

      setMessages((previous) => {
        const updated = [...previous];
        const last = updated[updated.length - 1];

        if (last?.role === "assistant" && !last.content) {
          updated[updated.length - 1] = {
            ...last,
            content: `Sorry, something went wrong: ${messageText}`,
          };
        }

        return updated;
      });
    } finally {
      setChatLoading(false);
    }
  }

  // --------------------------------------------------
  // UI HELPERS
  // --------------------------------------------------

  function openPage(nextPage: Page) {
    setPage(nextPage);
    setSelectedRestaurant(null);
    setSelectedOrder(null);
    setSearch("");
    setError("");
    setMobileMenuOpen(false);
    setLocationOpen(false);

    if (nextPage === "orders") {
      loadOrders();
    }

    if (nextPage === "cart") {
      loadCart();
    }
  }

  function statusColor(status: string) {
    const value = status.toLowerCase();

    if (
      value.includes("deliver") ||
      value.includes("complete") ||
      value.includes("accept")
    ) {
      return "bg-green-50 text-green-700";
    }

    if (
      value.includes("cancel") ||
      value.includes("fail")
    ) {
      return "bg-red-50 text-red-700";
    }

    return "bg-orange-50 text-orange-700";
  }

  const cartCount = cart?.total_items ?? 0;

  // --------------------------------------------------
  // LOCATION SELECTOR
  // --------------------------------------------------

  function LocationDropdown() {
    return (
      <div className="absolute left-0 top-full z-[55] mt-4 w-[min(340px,calc(100vw-32px))] overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-2xl">
        <div className="border-b border-gray-100 p-5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-extrabold">
                Choose your location
              </h3>
              <p className="mt-1 text-xs text-gray-500">
                Select your delivery city
              </p>
            </div>

            <button
              onClick={() => setLocationOpen(false)}
              className="rounded-lg p-2 text-gray-400 transition hover:bg-gray-100 hover:text-[#FC8019]"
              aria-label="Close location selector"
            >
              <X size={18} />
            </button>
          </div>

          <div className="mt-4 flex items-center gap-3 rounded-xl border border-gray-200 px-3 transition focus-within:border-[#FC8019]">
            <Search size={18} className="shrink-0 text-gray-400" />

            <input
              autoFocus
              value={locationSearch}
              onChange={(event) =>
                setLocationSearch(event.target.value)
              }
              placeholder="Search your city..."
              className="w-full bg-transparent py-3 text-sm outline-none"
            />

            {locationSearch && (
              <button
                onClick={() => setLocationSearch("")}
                className="text-gray-400 hover:text-[#FC8019]"
              >
                <X size={16} />
              </button>
            )}
          </div>
        </div>

        <div className="max-h-64 overflow-y-auto p-2">
          {filteredCities.map((item) => {
            const selected = city === item;

            return (
              <button
                key={item}
                disabled={locationSaving}
                onClick={() => changeCity(item)}
                className={`flex w-full items-center justify-between rounded-xl px-4 py-3.5 text-left transition ${
                  selected
                    ? "bg-orange-50 text-[#E96F0C]"
                    : "text-[#282C3F] hover:bg-gray-50"
                } disabled:opacity-50`}
              >
                <span className="flex items-center gap-3">
                  <span
                    className={`flex h-9 w-9 items-center justify-center rounded-lg ${
                      selected
                        ? "bg-[#FC8019] text-white"
                        : "bg-gray-100 text-gray-500"
                    }`}
                  >
                    <MapPin size={17} />
                  </span>

                  <span>
                    <span className="block text-sm font-bold">
                      {item}
                    </span>

                    {selected && (
                      <span className="mt-0.5 block text-[11px] font-medium text-[#E96F0C]">
                        Current delivery location
                      </span>
                    )}
                  </span>
                </span>

                {selected && (
                  <Check size={18} className="text-[#FC8019]" />
                )}
              </button>
            );
          })}

          {!filteredCities.length && (
            <div className="px-4 py-8 text-center">
              <MapPin
                size={28}
                className="mx-auto text-gray-300"
              />
              <p className="mt-3 text-sm font-bold">
                No city found
              </p>
              <p className="mt-1 text-xs text-gray-500">
                Try searching another city.
              </p>
            </div>
          )}
        </div>

        <div className="border-t border-gray-100 bg-gray-50 px-5 py-3">
          <p className="text-center text-[11px] font-medium text-gray-500">
            Available in {AVAILABLE_CITIES.length} cities
          </p>
        </div>
      </div>
    );
  }

  // --------------------------------------------------
  // RENDER
  // --------------------------------------------------

  return (
    <main className="min-h-screen bg-[#FAFAFA] text-[#282C3F]">

      {/* HEADER */}

      <header className="sticky top-0 z-40 border-b border-gray-100 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">

          <button
            onClick={goHome}
            className="flex items-center gap-2"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#FC8019] text-xl font-black text-white">
              T
            </div>

            <span className="text-2xl font-extrabold">
              twiggy<span className="text-[#FC8019]">.</span>
            </span>
          </button>

          {/* DESKTOP LOCATION SELECTOR */}

          <div className="relative hidden md:block">
            <div className="flex items-center gap-2">
              <MapPin className="text-[#FC8019]" size={21} />

              <div>
                <p className="text-xs text-gray-400">
                  Delivering to
                </p>

                <button
                  onClick={() => {
                    setLocationOpen(!locationOpen);
                    setLocationSearch("");
                  }}
                  className="flex items-center gap-1 text-sm font-bold transition hover:text-[#FC8019]"
                >
                  {city}
                  <ChevronDown
                    size={14}
                    className={`transition ${
                      locationOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>
              </div>
            </div>

            {locationOpen && <LocationDropdown />}
          </div>

          <nav className="hidden items-center gap-7 lg:flex">
            <button
              onClick={() => openPage("genie")}
              className={`flex items-center gap-2 text-sm font-semibold hover:text-[#FC8019] ${
                page === "genie" ? "text-[#FC8019]" : ""
              }`}
            >
              <Sparkles size={19} />
              Genie AI
            </button>

            <button
              onClick={() => openPage("orders")}
              className="flex items-center gap-2 text-sm font-semibold hover:text-[#FC8019]"
            >
              <History size={19} />
              Orders
            </button>

            <button
              onClick={() => setCartOpen(true)}
              className="relative flex items-center gap-2 text-sm font-semibold hover:text-[#FC8019]"
            >
              <ShoppingBag size={20} />
              Cart

              {cartCount > 0 && (
                <span className="absolute -right-3 -top-3 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#FC8019] px-1 text-[10px] text-white">
                  {cartCount}
                </span>
              )}
            </button>

            <button
              onClick={() => {
                if (accessToken) {
                  openPage("profile");
                } else {
                  setAuthMode("login");
                  setAuthOpen(true);
                }
              }}
              className="flex items-center gap-2 text-sm font-semibold hover:text-[#FC8019]"
            >
              <User size={19} />
              Account
            </button>
          </nav>

          <button
            className="relative rounded-lg p-2 transition hover:bg-orange-50 hover:text-[#FC8019] lg:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? (
              <X size={24} />
            ) : (
              <MenuIcon size={25} />
            )}
          </button>
        </div>

        {/* MOBILE MENU */}

        {mobileMenuOpen && (
          <div className="border-t border-gray-100 bg-white p-4 lg:hidden">
            <div className="flex flex-col gap-4">

              {/* MOBILE LOCATION */}

              <div className="relative rounded-xl border border-gray-100 bg-[#FAFAFA] p-4">
                <p className="text-xs font-medium text-gray-400">
                  Delivering to
                </p>

                <button
                  onClick={() => {
                    setLocationOpen(!locationOpen);
                    setLocationSearch("");
                  }}
                  className="mt-1 flex w-full items-center justify-between"
                >
                  <span className="flex items-center gap-2 text-sm font-bold">
                    <MapPin
                      size={18}
                      className="text-[#FC8019]"
                    />
                    {city}
                  </span>

                  <ChevronDown
                    size={17}
                    className={`transition ${
                      locationOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {locationOpen && <LocationDropdown />}
              </div>

              <button
                onClick={() => openPage("genie")}
                className="flex items-center gap-3 rounded-lg py-2 text-left text-sm font-semibold hover:text-[#FC8019]"
              >
                <Sparkles size={19} />
                Genie AI
              </button>

              <button
                onClick={() => openPage("orders")}
                className="flex items-center gap-3 rounded-lg py-2 text-left text-sm font-semibold hover:text-[#FC8019]"
              >
                <History size={19} />
                Orders
              </button>

              <button
                onClick={() => openPage("cart")}
                className="flex items-center gap-3 rounded-lg py-2 text-left text-sm font-semibold hover:text-[#FC8019]"
              >
                <ShoppingBag size={19} />
                Cart ({cartCount})
              </button>

              <button
                onClick={() => {
                  setMobileMenuOpen(false);

                  if (accessToken) {
                    openPage("profile");
                  } else {
                    setAuthMode("login");
                    setAuthOpen(true);
                  }
                }}
                className="flex items-center gap-3 rounded-lg py-2 text-left text-sm font-semibold hover:text-[#FC8019]"
              >
                <User size={19} />
                Account
              </button>
            </div>
          </div>
        )}
      </header>

      {/* NOTIFICATIONS */}

      {(error || notice) && (
        <div
          className={`fixed right-4 top-20 z-[80] flex max-w-md items-start gap-3 rounded-xl border p-4 shadow-lg ${
            error
              ? "border-red-100 bg-white text-red-700"
              : "border-green-100 bg-white text-green-700"
          }`}
        >
          {error ? (
            <AlertCircle size={19} className="shrink-0" />
          ) : (
            <CheckCircle2 size={19} className="shrink-0" />
          )}

          <p className="flex-1 text-sm">{error || notice}</p>

          <button
            onClick={() => {
              setError("");
              setNotice("");
            }}
          >
            <X size={17} />
          </button>
        </div>
      )}

      {/* HOME */}

      {page === "home" && !selectedRestaurant && (
        <>
          <section className="bg-[#FFF8F2]">
            <div className="mx-auto grid max-w-7xl items-center gap-10 px-6 py-14 md:grid-cols-2 md:py-20">
              <div>
                <span className="inline-flex items-center gap-2 rounded-full bg-orange-100 px-4 py-2 text-xs font-bold text-[#E66D0B]">
                  <Sparkles size={14} />
                  GOOD FOOD. GOOD MOOD.
                </span>

                <h1 className="mt-6 max-w-xl text-4xl font-extrabold leading-tight sm:text-5xl lg:text-6xl">
                  Hungry? We&apos;ve got
                  <span className="text-[#FC8019]">
                    {" "}you covered.
                  </span>
                </h1>

                <p className="mt-5 max-w-lg text-base leading-7 text-[#686B78]">
                  Discover great restaurants, explore delicious menus
                  and order your favourite food with Twiggy Genie.
                </p>

                <div className="mt-8 flex max-w-xl items-center rounded-xl border border-gray-200 bg-white p-2 shadow-sm focus-within:border-[#FC8019]">
                  <Search
                    className="ml-3 shrink-0 text-gray-400"
                    size={21}
                  />

                  <input
                    value={search}
                    onChange={(event) => {
                      setSearch(event.target.value);
                      setCategory("");
                    }}
                    placeholder="Search restaurants or cuisines..."
                    className="w-full bg-transparent px-3 py-3 text-sm outline-none"
                  />

                  {search && (
                    <button
                      onClick={() => setSearch("")}
                      className="mr-2 text-gray-400"
                    >
                      <X size={17} />
                    </button>
                  )}
                </div>

                <button
                  onClick={() => openPage("genie")}
                  className="mt-5 flex items-center gap-2 text-sm font-bold text-[#FC8019]"
                >
                  <Sparkles size={18} />
                  Ask Twiggy Genie what to eat
                  <ArrowRight size={16} />
                </button>
              </div>

              <div className="hidden justify-center md:flex">
                <div className="h-80 w-80 overflow-hidden rounded-full bg-[#FFE5CF] shadow-lg lg:h-96 lg:w-96">
                  <img
                    src="https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=900"
                    alt="Fresh food bowl"
                    className="h-full w-full object-cover"
                  />
                </div>
              </div>
            </div>
          </section>

          {/* CATEGORIES */}

          <section className="mx-auto max-w-7xl px-6 py-12">
            <h2 className="mb-7 text-2xl font-extrabold">
              What&apos;s on your mind?
            </h2>

            <div className="grid grid-cols-4 gap-5 sm:grid-cols-4 md:grid-cols-8">
              {categories.map((item) => {
                const Icon = item.icon;

                return (
                  <button
                    key={item.name}
                    onClick={() => {
                      setCategory(item.name);
                      setSearch("");
                    }}
                    className="group flex flex-col items-center gap-3"
                  >
                    <div
                      className={`flex h-16 w-16 items-center justify-center rounded-full transition group-hover:-translate-y-1 sm:h-20 sm:w-20 ${
                        category === item.name
                          ? "bg-[#FC8019] text-white"
                          : "bg-[#FFF5EC] text-[#FC8019] group-hover:bg-orange-100"
                      }`}
                    >
                      <Icon size={30} strokeWidth={1.7} />
                    </div>

                    <span className="text-center text-xs font-semibold sm:text-sm">
                      {item.name}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          {/* RESTAURANTS */}

          <section className="bg-[#FAFAFA] py-12">
            <div className="mx-auto max-w-7xl px-6">
              <div className="mb-8 flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h2 className="text-2xl font-extrabold">
                    Restaurants in {city}
                  </h2>

                  <p className="mt-2 text-sm text-gray-500">
                    {filteredRestaurants.length} restaurants available
                  </p>
                </div>

                {(category || search) && (
                  <button
                    onClick={() => {
                      setCategory("");
                      setSearch("");
                    }}
                    className="text-sm font-semibold text-[#FC8019]"
                  >
                    Clear filters
                  </button>
                )}
              </div>

              {loading ? (
                <div className="py-20 text-center">
                  <Loader2
                    className="mx-auto animate-spin text-[#FC8019]"
                    size={32}
                  />

                  <p className="mt-4 text-sm text-gray-500">
                    Loading restaurants...
                  </p>
                </div>
              ) : (
                <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
                  {filteredRestaurants.map((restaurant) => (
                    <button
                      key={restaurant.id}
                      onClick={() => openRestaurant(restaurant)}
                      className="group overflow-hidden rounded-2xl border border-gray-100 bg-white text-left shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
                    >
                      <div className="relative flex h-44 items-center justify-center bg-[#FFF0E3]">
                        <Utensils
                          size={54}
                          className="text-[#FC8019]"
                        />

                        <span className="absolute bottom-3 left-3 rounded-md bg-[#282C3F] px-3 py-1.5 text-xs font-bold text-white">
                          {restaurant.is_open ? "OPEN NOW" : "CLOSED"}
                        </span>
                      </div>

                      <div className="p-4">
                        <h3 className="text-lg font-bold">
                          {restaurant.name}
                        </h3>

                        <p className="mt-1 text-sm text-gray-500">
                          {restaurant.cuisine}
                        </p>

                        <p className="mt-2 line-clamp-2 text-xs leading-5 text-gray-400">
                          {restaurant.description}
                        </p>

                        <div className="mt-4 flex items-center justify-between border-t border-gray-100 pt-3 text-xs font-semibold">
                          <span className="flex items-center gap-1">
                            <Star
                              size={15}
                              className="fill-green-600 text-green-600"
                            />
                            {Number(restaurant.rating).toFixed(1)}
                          </span>

                          <span className="text-gray-500">
                            {"₹".repeat(
                              Math.max(1, restaurant.price_band || 1)
                            )}
                          </span>
                        </div>
                      </div>
                    </button>
                  ))}

                  {!filteredRestaurants.length && (
                    <div className="col-span-full rounded-xl bg-white p-12 text-center">
                      <Search
                        size={34}
                        className="mx-auto text-gray-300"
                      />

                      <h3 className="mt-4 font-bold">
                        No restaurants found
                      </h3>

                      <p className="mt-2 text-sm text-gray-500">
                        Try another restaurant or cuisine.
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </section>
        </>
      )}

      {/* RESTAURANT MENU */}

      {page === "home" && selectedRestaurant && (
        <section className="min-h-screen bg-[#FAFAFA] py-10">
          <div className="mx-auto max-w-7xl px-6">
            <button
              onClick={() => {
                setSelectedRestaurant(null);
                setDishes([]);
                setSearch("");
                setError("");
              }}
              className="mb-8 flex items-center gap-2 text-sm font-semibold text-[#FC8019]"
            >
              <ArrowLeft size={18} />
              Back to restaurants
            </button>

            <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-5">
                <div>
                  <h1 className="text-3xl font-extrabold">
                    {selectedRestaurant.name}
                  </h1>

                  <p className="mt-2 text-sm text-gray-500">
                    {selectedRestaurant.cuisine} · {selectedRestaurant.city}
                  </p>

                  <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-500">
                    {selectedRestaurant.description}
                  </p>
                </div>

                <div className="rounded-xl border border-gray-100 p-4">
                  <span className="flex items-center gap-2 font-bold">
                    <Star
                      size={17}
                      className="fill-green-600 text-green-600"
                    />
                    {Number(selectedRestaurant.rating).toFixed(1)}
                  </span>

                  <p
                    className={`mt-2 text-xs font-semibold ${
                      selectedRestaurant.is_open
                        ? "text-green-600"
                        : "text-red-600"
                    }`}
                  >
                    {selectedRestaurant.is_open
                      ? "Open now"
                      : "Currently closed"}
                  </p>
                </div>
              </div>
            </div>

            <div className="my-8">
              <h2 className="text-2xl font-extrabold">Menu</h2>

              <p className="mt-1 text-sm text-gray-500">
                Explore dishes from {selectedRestaurant.name}
              </p>
            </div>

            <div className="mb-8 flex items-center rounded-xl border border-gray-200 bg-white p-2">
              <Search className="ml-3 text-gray-400" size={20} />

              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search dishes..."
                className="w-full bg-transparent px-3 py-3 text-sm outline-none"
              />

              {search && (
                <button
                  onClick={() => setSearch("")}
                  className="mr-2 text-gray-400"
                >
                  <X size={17} />
                </button>
              )}
            </div>

            {menuLoading ? (
              <div className="py-20 text-center">
                <Loader2
                  className="mx-auto animate-spin text-[#FC8019]"
                  size={32}
                />

                <p className="mt-4 text-sm text-gray-500">
                  Loading menu...
                </p>
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2">
                {filteredDishes.map((dish) => (
                  <article
                    key={dish.id}
                    className="flex gap-4 rounded-2xl border border-gray-100 bg-white p-4 shadow-sm sm:gap-5 sm:p-5"
                  >
                    <div className="flex h-24 w-24 shrink-0 items-center justify-center rounded-xl bg-[#FFF0E3] sm:h-28 sm:w-28">
                      <Utensils
                        size={32}
                        className="text-[#FC8019]"
                      />
                    </div>

                    <div className="min-w-0 flex-1">
                      <div className="flex items-start justify-between gap-3">
                        <h3 className="font-bold">{dish.name}</h3>

                        <span
                          className={`h-3 w-3 shrink-0 rounded-sm border-2 ${
                            dish.veg_type === "veg"
                              ? "border-green-600 bg-green-600"
                              : dish.veg_type === "egg"
                                ? "border-yellow-500 bg-yellow-500"
                                : "border-red-600 bg-red-600"
                          }`}
                        />
                      </div>

                      <p className="mt-2 font-bold">
                        {money(dish.price)}
                      </p>

                      <div className="mt-2 flex flex-wrap gap-3 text-xs text-gray-500">
                        <span className="flex items-center gap-1">
                          <Star
                            size={13}
                            className="fill-green-600 text-green-600"
                          />
                          {Number(dish.rating).toFixed(1)}
                        </span>

                        <span className="flex items-center gap-1">
                          <Clock3 size={13} />
                          {dish.prep_minutes} min
                        </span>

                        <span className="flex items-center gap-1">
                          <Flame size={13} />
                          Spice {dish.spice_level}
                        </span>
                      </div>

                      <div className="mt-3 flex flex-wrap gap-2">
                        {dish.jain_friendly && (
                          <span className="rounded-md bg-green-50 px-2 py-1 text-xs font-medium text-green-700">
                            <Leaf
                              className="mr-1 inline"
                              size={12}
                            />
                            Jain friendly
                          </span>
                        )}

                        {dish.allergens?.length > 0 && (
                          <span className="rounded-md bg-orange-50 px-2 py-1 text-xs text-orange-700">
                            Allergens: {dish.allergens.join(", ")}
                          </span>
                        )}
                      </div>

                      <button
                        disabled={
                          !selectedRestaurant.is_open || actionLoading
                        }
                        onClick={() => addToCart(dish)}
                        className="mt-4 flex items-center gap-2 rounded-lg border border-[#FC8019] px-4 py-2 text-xs font-bold text-[#FC8019] transition hover:bg-[#FC8019] hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        <Plus size={15} />
                        Add
                      </button>
                    </div>
                  </article>
                ))}

                {!filteredDishes.length && !menuLoading && (
                  <div className="col-span-full rounded-xl bg-white p-10 text-center text-sm text-gray-500">
                    No dishes found.
                  </div>
                )}
              </div>
            )}
          </div>
        </section>
      )}

      {/* CART PAGE */}

      {page === "cart" && (
        <section className="min-h-screen px-4 py-10 sm:px-6">
          <div className="mx-auto max-w-4xl">
            <button
              onClick={goHome}
              className="mb-8 flex items-center gap-2 text-sm font-semibold text-[#FC8019]"
            >
              <ArrowLeft size={18} />
              Continue shopping
            </button>

            <h1 className="text-3xl font-extrabold">Your cart</h1>

            <p className="mt-2 text-sm text-gray-500">
              Review your selected dishes before checkout.
            </p>

            {cartLoading ? (
              <div className="py-20 text-center">
                <Loader2
                  className="mx-auto animate-spin text-[#FC8019]"
                  size={32}
                />
              </div>
            ) : !cart?.items?.length ? (
              <div className="mt-8 rounded-2xl bg-white p-12 text-center shadow-sm">
                <ShoppingBag
                  size={48}
                  className="mx-auto text-gray-300"
                />

                <h2 className="mt-5 text-xl font-bold">
                  Your cart is empty
                </h2>

                <p className="mt-2 text-sm text-gray-500">
                  Add some delicious dishes to get started.
                </p>

                <button
                  onClick={goHome}
                  className="primary-button mt-6"
                >
                  Explore restaurants
                </button>
              </div>
            ) : (
              <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_340px]">
                <div className="rounded-2xl bg-white p-5 shadow-sm">
                  <div className="mb-5 flex items-center justify-between">
                    <h2 className="font-bold">
                      Cart items ({cart.total_items})
                    </h2>

                    <button
                      onClick={clearCart}
                      className="flex items-center gap-1 text-xs font-semibold text-red-500"
                    >
                      <Trash2 size={15} />
                      Clear cart
                    </button>
                  </div>

                  <div className="divide-y divide-gray-100">
                    {cart.items.map((item) => (
                      <div
                        key={item.id}
                        className="flex flex-wrap items-center justify-between gap-4 py-5"
                      >
                        <div className="min-w-0 flex-1">
                          <h3 className="font-bold">
                            {item.dish_name}
                          </h3>

                          <p className="mt-1 text-sm text-gray-500">
                            {money(item.unit_price)}
                          </p>

                          <p className="mt-1 text-xs font-semibold">
                            Subtotal: {money(item.subtotal)}
                          </p>
                        </div>

                        <div className="flex items-center gap-3">
                          <div className="flex items-center gap-3 rounded-lg border border-[#FC8019] px-2 py-1.5 text-[#FC8019]">
                            <button
                              disabled={actionLoading}
                              onClick={() =>
                                updateCartItem(
                                  item.id,
                                  item.quantity - 1
                                )
                              }
                            >
                              <Minus size={14} />
                            </button>

                            <span className="min-w-4 text-center text-sm font-bold">
                              {item.quantity}
                            </span>

                            <button
                              disabled={actionLoading}
                              onClick={() =>
                                updateCartItem(
                                  item.id,
                                  item.quantity + 1
                                )
                              }
                            >
                              <Plus size={14} />
                            </button>
                          </div>

                          <button
                            disabled={actionLoading}
                            onClick={() => removeCartItem(item.id)}
                            className="text-gray-400 hover:text-red-500"
                          >
                            <Trash2 size={17} />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="h-fit rounded-2xl bg-white p-6 shadow-sm">
                  <h2 className="text-lg font-bold">Bill details</h2>

                  <div className="mt-5 flex justify-between text-sm">
                    <span className="text-gray-500">Item total</span>
                    <span>{money(cart.total_price)}</span>
                  </div>

                  <div className="mt-4 flex justify-between text-sm">
                    <span className="text-gray-500">
                      Delivery and taxes
                    </span>
                    <span>Calculated at checkout</span>
                  </div>

                  <div className="my-5 border-t border-dashed border-gray-200" />

                  <div className="flex justify-between font-bold">
                    <span>Cart total</span>
                    <span>{money(cart.total_price)}</span>
                  </div>

                  <button
                    disabled={actionLoading}
                    onClick={previewCheckout}
                    className="primary-button mt-7 w-full"
                  >
                    {actionLoading ? (
                      <Loader2
                        size={18}
                        className="animate-spin"
                      />
                    ) : (
                      <>
                        Proceed to checkout
                        <ArrowRight size={17} />
                      </>
                    )}
                  </button>
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* CHECKOUT PREVIEW */}

      {checkoutPreview && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/50 p-4">
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-extrabold">
                Order summary
              </h2>

              <button
                onClick={() => setCheckoutPreview(null)}
                className="text-gray-400"
              >
                <X size={22} />
              </button>
            </div>

            <p className="mt-2 text-sm text-gray-500">
              Review your order before placing it.
            </p>

            <div className="mt-6 space-y-4">
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Restaurants</span>
                <span>{checkoutPreview.restaurant_count}</span>
              </div>

              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Subtotal</span>
                <span>{money(checkoutPreview.subtotal)}</span>
              </div>

              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Delivery fee</span>
                <span>{money(checkoutPreview.delivery_fee)}</span>
              </div>

              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Taxes</span>
                <span>{money(checkoutPreview.tax_amount)}</span>
              </div>

              <div className="border-t border-dashed border-gray-200 pt-4">
                <div className="flex justify-between text-lg font-extrabold">
                  <span>Total payable</span>
                  <span>{money(checkoutPreview.total_amount)}</span>
                </div>
              </div>
            </div>

            <p className="mt-5 rounded-lg bg-orange-50 p-3 text-xs leading-5 text-orange-800">
              Your confirmation is time-limited. If it expires or
              your cart changes, create a new checkout preview.
            </p>

            <button
              disabled={actionLoading}
              onClick={placeOrder}
              className="primary-button mt-6 w-full"
            >
              {actionLoading ? (
                <Loader2
                  size={18}
                  className="animate-spin"
                />
              ) : (
                <>
                  Confirm and place order
                  <ArrowRight size={17} />
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {/* ORDERS */}

      {page === "orders" && (
        <section className="min-h-screen px-4 py-10 sm:px-6">
          <div className="mx-auto max-w-4xl">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-3xl font-extrabold">
                  Your orders
                </h1>

                <p className="mt-2 text-sm text-gray-500">
                  View your orders and delivery progress.
                </p>
              </div>

              <button
                onClick={loadOrders}
                className="rounded-lg border border-gray-200 p-3 hover:text-[#FC8019]"
              >
                <RefreshCw size={18} />
              </button>
            </div>

            {selectedOrder ? (
              <div className="mt-8 rounded-2xl bg-white p-6 shadow-sm">
                <button
                  onClick={() => setSelectedOrder(null)}
                  className="mb-6 flex items-center gap-2 text-sm font-semibold text-[#FC8019]"
                >
                  <ArrowLeft size={17} />
                  Back to orders
                </button>

                <h2 className="text-xl font-extrabold">
                  Order #{selectedOrder.id}
                </h2>

                <span
                  className={`mt-4 inline-flex rounded-full px-3 py-1.5 text-xs font-bold ${statusColor(
                    selectedOrder.status
                  )}`}
                >
                  {selectedOrder.status}
                </span>

                <div className="mt-6 space-y-4 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Restaurant</span>
                    <span>{selectedOrder.restaurant_id}</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-gray-500">Order total</span>
                    <span className="font-bold">
                      {money(selectedOrder.total_amount)}
                    </span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-gray-500">Placed on</span>
                    <span>
                      {new Date(selectedOrder.created_at).toLocaleString()}
                    </span>
                  </div>
                </div>

                {selectedOrder.items?.length ? (
                  <div className="mt-6 border-t border-gray-100 pt-5">
                    <h3 className="font-bold">Items</h3>

                    {selectedOrder.items.map((item, index) => (
                      <div
                        key={index}
                        className="flex justify-between py-3 text-sm"
                      >
                        <span>{item.dish_name || "Dish"}</span>
                        <span>Qty: {item.quantity || 1}</span>
                      </div>
                    ))}
                  </div>
                ) : null}

                <button
                  onClick={() =>
                    openCheckoutTracking(
                      selectedOrder.checkout_session_id
                    )
                  }
                  className="secondary-button mt-6 w-full"
                >
                  <Package size={17} />
                  Track checkout
                </button>

                {![
                  "delivered",
                  "cancelled",
                  "completed",
                ].includes(selectedOrder.status.toLowerCase()) && (
                  <button
                    disabled={actionLoading}
                    onClick={() => cancelOrder(selectedOrder.id)}
                    className="mt-3 w-full rounded-lg border border-red-200 px-5 py-3 text-sm font-bold text-red-600 hover:bg-red-50"
                  >
                    Cancel order
                  </button>
                )}
              </div>
            ) : (
              <div className="mt-8 space-y-4">
                {orders.map((order) => (
                  <button
                    key={order.id}
                    onClick={() => openOrder(order)}
                    className="flex w-full flex-wrap items-center justify-between gap-4 rounded-2xl bg-white p-5 text-left shadow-sm transition hover:shadow-md"
                  >
                    <div className="flex items-center gap-4">
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-orange-50 text-[#FC8019]">
                        <Store size={23} />
                      </div>

                      <div>
                        <h3 className="font-bold">
                          Order #{order.id}
                        </h3>

                        <p className="mt-1 text-xs text-gray-500">
                          {order.restaurant_id} ·{" "}
                          {new Date(order.created_at).toLocaleDateString()}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <p className="font-bold">
                          {money(order.total_amount)}
                        </p>

                        <span
                          className={`mt-1 inline-flex rounded-full px-2 py-1 text-[10px] font-bold ${statusColor(
                            order.status
                          )}`}
                        >
                          {order.status}
                        </span>
                      </div>

                      <ChevronRight
                        size={18}
                        className="text-gray-400"
                      />
                    </div>
                  </button>
                ))}

                {!orders.length && (
                  <div className="rounded-2xl bg-white p-12 text-center">
                    <Package
                      size={44}
                      className="mx-auto text-gray-300"
                    />

                    <h2 className="mt-5 font-bold">
                      No orders yet
                    </h2>

                    <p className="mt-2 text-sm text-gray-500">
                      Your orders will appear here.
                    </p>

                    <button
                      onClick={goHome}
                      className="primary-button mt-6"
                    >
                      Explore restaurants
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </section>
      )}

      {/* GENIE CHAT */}

      {page === "genie" && (
        <section className="min-h-[calc(100vh-72px)] bg-white">
          <div className="mx-auto flex min-h-[calc(100vh-72px)] max-w-5xl flex-col">

            <div className="border-b border-gray-100 px-5 py-5 sm:px-8">
              <div className="flex items-center gap-4">

                <button
                  onClick={goHome}
                  aria-label="Back to home"
                  className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-gray-200 text-[#282C3F] transition hover:border-[#FC8019] hover:bg-orange-50 hover:text-[#FC8019]"
                >
                  <ArrowLeft size={20} />
                </button>

                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FC8019] text-white">
                  <Sparkles size={22} />
                </div>

                <div className="min-w-0">
                  <h1 className="text-lg font-extrabold">
                    Twiggy Genie
                  </h1>

                  <p className="text-xs text-gray-500">
                    Your AI food assistant · {city}
                  </p>
                </div>
              </div>
            </div>

            <div className="flex-1 space-y-6 overflow-y-auto px-5 py-8 sm:px-8">
              {!messages.length && (
                <div className="mx-auto max-w-xl py-12 text-center">
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-orange-50 text-[#FC8019]">
                    <Sparkles size={32} />
                  </div>

                  <h2 className="mt-6 text-2xl font-extrabold">
                    What are you craving today?
                  </h2>

                  <p className="mt-3 text-sm leading-6 text-gray-500">
                    Ask me to find restaurants, recommend dishes
                    or help you choose your next meal in {city}.
                  </p>

                  <div className="mt-8 grid gap-3 sm:grid-cols-2">
                    {[
                      `Find the best biryani in ${city}`,
                      "Suggest vegetarian food",
                      "Show me affordable restaurants",
                      "Recommend something healthy",
                    ].map((suggestion) => (
                      <button
                        key={suggestion}
                        onClick={() => setChatInput(suggestion)}
                        className="rounded-xl border border-gray-200 p-4 text-left text-sm font-medium transition hover:border-[#FC8019] hover:bg-orange-50"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-5 py-4 text-sm leading-7 ${
                      message.role === "user"
                        ? "rounded-br-sm bg-[#FC8019] text-white"
                        : "rounded-bl-sm bg-[#F6F6F7] text-[#282C3F]"
                    }`}
                  >
                    {message.content ||
                      (chatLoading && index === messages.length - 1 ? (
                        <Loader2
                          size={17}
                          className="animate-spin text-[#FC8019]"
                        />
                      ) : null)}
                  </div>
                </div>
              ))}

              <div ref={chatEndRef} />
            </div>

            <div className="border-t border-gray-100 p-4 sm:p-6">
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  sendChatMessage();
                }}
                className="flex items-end gap-3 rounded-2xl border border-gray-200 bg-white p-2 shadow-sm focus-within:border-[#FC8019]"
              >
                <textarea
                  value={chatInput}
                  onChange={(event) => setChatInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (
                      event.key === "Enter" &&
                      !event.shiftKey
                    ) {
                      event.preventDefault();
                      sendChatMessage();
                    }
                  }}
                  placeholder="Ask Twiggy Genie anything..."
                  rows={1}
                  className="max-h-32 min-h-12 flex-1 resize-none bg-transparent px-3 py-3 text-sm outline-none"
                />

                <button
                  type="submit"
                  disabled={!chatInput.trim() || chatLoading}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FC8019] text-white transition hover:bg-[#E96F0C] disabled:opacity-40"
                >
                  {chatLoading ? (
                    <Loader2
                      size={19}
                      className="animate-spin"
                    />
                  ) : (
                    <Send size={19} />
                  )}
                </button>
              </form>

              <p className="mt-3 text-center text-[11px] text-gray-400">
                Twiggy Genie can make mistakes. Review your order before confirming.
              </p>
            </div>
          </div>
        </section>
      )}

      {/* PROFILE */}

      {page === "profile" && (
        <section className="min-h-screen px-4 py-10 sm:px-6">
          <div className="mx-auto max-w-3xl">
            <h1 className="text-3xl font-extrabold">
              My account
            </h1>

            <p className="mt-2 text-sm text-gray-500">
              Manage your Twiggy Genie account.
            </p>

            <div className="mt-8 rounded-2xl bg-white p-6 shadow-sm">
              <div className="flex items-center gap-4">
                <div className="flex h-14 w-14 items-center justify-center rounded-full bg-orange-50 text-[#FC8019]">
                  <User size={27} />
                </div>

                <div>
                  <h2 className="font-bold">Account settings</h2>

                  <p className="text-xs text-gray-500">
                    Authentication and account access
                  </p>
                </div>
              </div>

              <div className="mt-7 space-y-4">
                {!accessToken && (
                  <button
                    onClick={() => {
                      setAuthMode("login");
                      setAuthOpen(true);
                    }}
                    className="flex w-full items-center justify-between rounded-xl border border-[#FC8019] p-4 text-sm font-semibold text-[#FC8019] transition hover:bg-orange-50"
                  >
                    Sign in or create an account
                    <ChevronRight size={18} />
                  </button>
                )}

                <button
                  onClick={() => openPage("orders")}
                  className="flex w-full items-center justify-between rounded-xl border border-gray-100 p-4 text-sm font-semibold hover:border-[#FC8019]"
                >
                  <span className="flex items-center gap-2">
                    <History size={18} />
                    Order history
                  </span>

                  <ChevronRight size={18} />
                </button>

                {accessToken && (
                  <button
                    onClick={logout}
                    className="flex w-full items-center gap-2 rounded-xl border border-red-100 p-4 text-sm font-semibold text-red-600 hover:bg-red-50"
                  >
                    <LogOut size={18} />
                    Sign out
                  </button>
                )}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* CART DRAWER */}

      {cartOpen && (
        <div className="fixed inset-0 z-[60] flex justify-end bg-black/40">
          <button
            aria-label="Close cart"
            onClick={() => setCartOpen(false)}
            className="absolute inset-0 cursor-default"
          />

          <aside className="relative z-10 flex h-full w-full max-w-md flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-gray-100 p-5">
              <div>
                <h2 className="text-xl font-extrabold">
                  Your cart
                </h2>

                <p className="text-xs text-gray-500">
                  {cartCount} items
                </p>
              </div>

              <button
                onClick={() => setCartOpen(false)}
                className="rounded-lg p-2 hover:bg-gray-100"
              >
                <X size={21} />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5">
              {cartLoading ? (
                <Loader2
                  size={28}
                  className="mx-auto mt-16 animate-spin text-[#FC8019]"
                />
              ) : !cart?.items?.length ? (
                <div className="mt-20 text-center">
                  <ShoppingCart
                    size={45}
                    className="mx-auto text-gray-300"
                  />

                  <h3 className="mt-5 font-bold">
                    Your cart is empty
                  </h3>

                  <p className="mt-2 text-sm text-gray-500">
                    Add something delicious.
                  </p>
                </div>
              ) : (
                <div className="divide-y divide-gray-100">
                  {cart.items.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between gap-3 py-5"
                    >
                      <div className="min-w-0 flex-1">
                        <h3 className="text-sm font-bold">
                          {item.dish_name}
                        </h3>

                        <p className="mt-1 text-xs text-gray-500">
                          {money(item.subtotal)}
                        </p>
                      </div>

                      <div className="flex items-center gap-2 rounded-lg border border-[#FC8019] px-2 py-1 text-[#FC8019]">
                        <button
                          onClick={() =>
                            updateCartItem(
                              item.id,
                              item.quantity - 1
                            )
                          }
                        >
                          <Minus size={13} />
                        </button>

                        <span className="text-xs font-bold">
                          {item.quantity}
                        </span>

                        <button
                          onClick={() =>
                            updateCartItem(
                              item.id,
                              item.quantity + 1
                            )
                          }
                        >
                          <Plus size={13} />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {cart?.items?.length ? (
              <div className="border-t border-gray-100 p-5">
                <div className="flex justify-between font-bold">
                  <span>Subtotal</span>
                  <span>{money(cart.total_price)}</span>
                </div>

                <button
                  onClick={() => {
                    setCartOpen(false);
                    setPage("cart");
                  }}
                  className="primary-button mt-5 w-full"
                >
                  View cart and checkout
                  <ArrowRight size={17} />
                </button>
              </div>
            ) : (
              <div className="border-t border-gray-100 p-5">
                <button
                  onClick={() => setCartOpen(false)}
                  className="secondary-button w-full"
                >
                  Continue browsing
                </button>
              </div>
            )}
          </aside>
        </div>
      )}

      {/* AUTH MODAL */}

      {authOpen && (
        <div className="fixed inset-0 z-[90] flex items-center justify-center bg-black/50 p-4">
          <div className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-extrabold">
                  {authMode === "login"
                    ? "Welcome back"
                    : "Create account"}
                </h2>

                <p className="mt-1 text-xs text-gray-500">
                  {authMode === "login"
                    ? "Sign in to continue ordering."
                    : "Join Twiggy Genie today."}
                </p>
              </div>

              <button
                onClick={() => setAuthOpen(false)}
                className="text-gray-400"
              >
                <X size={22} />
              </button>
            </div>

            {/* AUTH MODE TABS */}

            <div className="mt-6 flex rounded-xl bg-gray-100 p-1">
              <button
                onClick={() => setAuthMode("login")}
                className={`flex-1 rounded-lg py-2 text-sm font-bold transition ${
                  authMode === "login"
                    ? "bg-[#FC8019] text-white shadow-sm"
                    : "text-gray-500 hover:text-[#FC8019]"
                }`}
              >
                Sign In
              </button>

              <button
                onClick={() => setAuthMode("register")}
                className={`flex-1 rounded-lg py-2 text-sm font-bold transition ${
                  authMode === "register"
                    ? "bg-[#FC8019] text-white shadow-sm"
                    : "text-gray-500 hover:text-[#FC8019]"
                }`}
              >
                Register
              </button>
            </div>

            <div className="mt-6 space-y-4">
              {authMode === "register" && (
                <>
                  <input
                    value={fullName}
                    onChange={(event) =>
                      setFullName(event.target.value)
                    }
                    placeholder="Full name"
                    className="w-full rounded-xl border border-gray-200 px-4 py-3 text-sm outline-none focus:border-[#FC8019]"
                  />

                  <input
                    value={address}
                    onChange={(event) =>
                      setAddress(event.target.value)
                    }
                    placeholder="Delivery address"
                    className="w-full rounded-xl border border-gray-200 px-4 py-3 text-sm outline-none focus:border-[#FC8019]"
                  />

                  <div>
                    <label className="mb-2 block text-xs font-semibold text-gray-500">
                      Delivery city
                    </label>

                    <select
                      value={city}
                      onChange={(event) =>
                        changeCity(event.target.value)
                      }
                      className="w-full rounded-xl border border-gray-200 px-4 py-3 text-sm outline-none focus:border-[#FC8019]"
                    >
                      {AVAILABLE_CITIES.map((item) => (
                        <option key={item} value={item}>
                          {item}
                        </option>
                      ))}
                    </select>
                  </div>

                  <select
                    value={diet}
                    onChange={(event) => setDiet(event.target.value)}
                    className="w-full rounded-xl border border-gray-200 px-4 py-3 text-sm outline-none focus:border-[#FC8019]"
                  >
                    <option value="veg">Vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="eggetarian">Eggetarian</option>
                    <option value="nonveg">Non-vegetarian</option>
                  </select>
                </>
              )}

              <div className="flex items-center gap-3 rounded-xl border border-gray-200 px-4 focus-within:border-[#FC8019]">
                <Mail size={18} className="text-gray-400" />

                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="Email address"
                  className="w-full py-3 text-sm outline-none"
                />
              </div>

              <div className="flex items-center gap-3 rounded-xl border border-gray-200 px-4 focus-within:border-[#FC8019]">
                <Lock size={18} className="text-gray-400" />

                <input
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Password"
                  className="w-full py-3 text-sm outline-none"
                />
              </div>

              <button
                disabled={
                  actionLoading ||
                  locationSaving ||
                  !email.trim() ||
                  !password.trim() ||
                  (authMode === "register" &&
                    (!fullName.trim() || !address.trim()))
                }
                onClick={handleAuth}
                className="primary-button w-full disabled:opacity-50"
              >
                {actionLoading ? (
                  <Loader2
                    size={18}
                    className="animate-spin"
                  />
                ) : authMode === "login" ? (
                  "Sign In"
                ) : (
                  "Create Account"
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* FOOTER */}

      <footer className="bg-[#282C3F] px-6 py-10 text-center text-sm text-gray-300">
        <p>
          <span className="font-bold text-white">twiggy.</span>
          {" "}— Good food, delivered with care.
        </p>

        <p className="mt-2 text-xs text-gray-400">
          Your food. Your city. Your choice.
        </p>
      </footer>
    </main>
  );
}
