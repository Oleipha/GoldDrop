<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GoldDrop - Кейсы</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
  body {
    background: var(--tg-theme-bg-color, #1a1a2e);
    color: var(--tg-theme-text-color, #ffffff);
    padding: 16px; 
    padding-bottom: 80px;
  }
  h1 { font-size: 22px; margin-bottom: 16px; text-align: center; font-weight: 700; }
  
  .balance-card {
    background: linear-gradient(135deg, #667eea, #764ba2);
    padding: 20px; border-radius: 16px; text-align: center;
    margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.2);
  }
  .balance-title { font-size: 14px; opacity: 0.9; margin-bottom: 5px; }
  .balance-value { font-size: 28px; font-weight: bold; }
  
  .section-title { font-size: 18px; font-weight: 600; margin: 20px 0 10px; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 5px; }
  
  .case-item {
    background: rgba(255,255,255,0.05); border-radius: 14px;
    padding: 16px; margin-bottom: 12px;
    display: flex; justify-content: space-between; align-items: center;
    border: 1px solid rgba(255,255,255,0.1);
    transition: transform 0.1s;
  }
  .case-item:active { transform: scale(0.98); }
  .case-info { flex: 1; }
  .case-name { font-weight: 600; font-size: 16px; margin-bottom: 4px; }
  .case-price { font-size: 14px; color: #667eea; font-weight: bold; }
  
  button {
    background: #667eea; color: #fff; border: none;
    padding: 10px 20px; border-radius: 10px;
    font-size: 14px; font-weight: 600; cursor: pointer;
    transition: background 0.2s;
  }
  button:active { background: #764ba2; }
  button:disabled { background: #444; color: #888; cursor: not-allowed; }
  
  .inv-item {
    background: rgba(255,255,255,0.05); border-radius: 12px;
    padding: 12px; margin-bottom: 10px;
    border: 1px solid rgba(255,255,255,0.1);
  }
  .inv-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
  .inv-name { font-size: 15px; font-weight: 500; }
  .inv-value { font-size: 14px; color: #4ade80; font-weight: bold; }
  
  .mult-row { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px; }
  .mult-btn {
    padding: 6px 12px; font-size: 12px;
    background: rgba(118, 75, 162, 0.5);
    border: 1px solid #764ba2;
    white-space: nowrap;
  }
  .mult-btn:active { background: #764ba2; }
  
  #toast {
    position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%);
    background: #333; color: #fff; padding: 14px 20px; border-radius: 12px;
    font-size: 14px; opacity: 0; transition: opacity 0.3s; pointer-events: none;
    max-width: 90%; text-align: center; z-index: 1000;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
  }
  #toast.show { opacity: 1; }
  .empty-text { text-align: center; opacity: 0.5; font-size: 14px; margin: 10px 0; }
</style>
</head>
<body>
  <h1>GoldDrop 🎁 </h1>
  
  <div class="balance-card">
    <div class="balance-title">Твой баланс</div>
    <div class="balance-value"><span id="balance">0</span> 💰 </div>
  </div>

  <div class="section-title">Кейсы</div>
  <div id="cases"></div>

  <div class="section-title">Инвентарь</div>
  <div id="inventory"><div class="empty-text">Пока пусто...</div></div>

  <div id="toast"></div>

<script>
  // Инициализация Telegram WebApp
  const tg = window.Telegram.WebApp;
  tg.ready();
  tg.expand(); // Разворачиваем на весь экран

  const initData = tg.initData;
  let currentBalance = 0;

  // Список кейсов (должен совпадать с server.py)
  const CASES_LIST = [
    { key: "common",    name: "🟢  Обычный",     price: 50 },
    { key: "rare",      name: "🔵  Редкий",      price: 150 },
    { key: "epic",      name: "🟣  Эпический",   price: 400 },
    { key: "legendary", name: "🟡  Легендарный", price: 1000 },
  ];

  // Множители апгрейд
23:11


а
  const MULTIPLIERS = [
    { key: "x1.5", label: "x1.5 (60%)" },
    { key: "x2",   label: "x2 (45%)" },
    { key: "x3",   label: "x3 (30%)" },
    { key: "x5",   label: "x5 (18%)" },
    { key: "x10",  label: "x10 (9%)" },
  ];

  // Показ всплывающего уведомления
  function toast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    setTimeout(() => el.classList.remove("show"), 3000);
  }

  // Универсальная функция для запросов к серверу
  async function api(path, options = {}) {
    const res = await fetch(path, options);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Произошла ошибка");
    }
    return res.json();
  }

  // Загрузка профиля (баланс + инвентарь)
  async function loadProfile() {
    try {
      const data = await api("/api/profile", {
        headers: { "X-Telegram-Init-Data": initData }
      });
      currentBalance = data.balance;
      document.getElementById("balance").textContent = data.balance;
      renderInventory(data.inventory);
    } catch (e) {
      toast("Ошибка загрузки данных: " + e.message);
    }
  }

  // Отрисовка кнопок кейсов
  function renderCases() {
    const container = document.getElementById("cases");
    container.innerHTML = CASES_LIST.map(c => `
      <div class="case-item">
        <div class="case-info">
          <div class="case-name">${c.name}</div>
          <div class="case-price">${c.price} 💰 </div>
        </div>
        <button onclick="openCase('${c.key}', this)">Открыть</button>
      </div>
    `).join("");
  }

  // Открытие кейса
  async function openCase(key, btnElement) {
    btnElement.disabled = true; // Блокируем кнопку от спама
    btnElement.textContent = "...";
    
    try {
      const data = await api("/api/open_case", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ init_data: initData, case_key: key })
      });
      
      currentBalance = data.new_balance;
      document.getElementById("balance").textContent = currentBalance;
      
      // Показываем, что выпало
      toast(`🎉  Выпало: ${data.result} (${data.value} 💰 )`);
      
      // Обновляем инвентарь
      loadProfile();
    } catch (e) {
      toast(e.message);
    } finally {
      btnElement.disabled = false;
      btnElement.textContent = "Открыть";
    }
  }

  // Отрисовка инвентаря
  function renderInventory(inventory) {
    const el = document.getElementById("inventory");
    if (!inventory || inventory.length === 0) {
      el.innerHTML = '<div class="empty-text">Пока пусто...</div>';
      return;
    }
    
    el.innerHTML = inventory.map(item => `
      <div class="inv-item">
        <div class="inv-header">
          <div class="inv-name">${item.name}</div>
          <div class="inv-value">${item.value} 💰 </div>
        </div>
        <div class="mult-row">
          ${MULTIPLIERS.map(m => `
            <button class="mult-btn" onclick="upgrade('${item.id}', '${m.key}', this)">${m.label}</button>
          `).join("")}
        </div>
      </div>
    `).join("");
  }

  // Апгрейд предмета
  async function upgrade(itemId, multKey, btnElement) {
    // Блокируем все кнопки в этом ряду, чтобы не нажали дважды
    const parent = btnElement.parentElement;
    const buttons = parent.querySelectorAll('button');
    buttons.forEach(b => b.disabled = true);
    
    try {
      const data = await api("/api/upgrade", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ init_data: initData, item_id: itemId, multiplier: multKey })
      });
      
      currentBalance = data.new_balance;
      document.getElementById("balance").textContent = currentBalance;
      toast(data.message);
      
      // Обновляем инвентарь (предмет либо сгорел, либо улучшился)
      loadProfile();
    } catch (e) {
      toast(e.message);
      buttons.
23:11
forEach(b => b.disabled = false); // Разблокируем, если была ошибка
    }
  }

  // Запуск при загрузке страницы
  renderCases();
  loadProfile();
</script>
</body>
</html>