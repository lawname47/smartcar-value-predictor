(function () {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const fuelIcons = {
    Petrol: '⛽',
    Diesel: '🛢️',
    Hybrid: '🔋',
    Electric: '⚡',
    CNG: '💨'
  };

  function setTheme(mode) {
    document.body.classList.toggle('light-mode', mode === 'light');
    localStorage.setItem('smartcar-theme', mode);
  }

  function initTheme() {
    const saved = localStorage.getItem('smartcar-theme') || 'dark';
    setTheme(saved);
    ['themeToggle', 'mobileThemeToggle'].forEach((id) => {
      const btn = document.getElementById(id);
      if (btn) {
        btn.addEventListener('click', () => {
          const isLight = document.body.classList.contains('light-mode');
          setTheme(isLight ? 'dark' : 'light');
        });
      }
    });
  }

  function initMobileMenu() {
    const btn = $('#mobileMenuBtn');
    const menu = $('#mobileMenu');
    if (btn && menu) {
      btn.addEventListener('click', () => menu.classList.toggle('hidden'));
    }
  }

  function initModals() {
    $$('[data-open-modal]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const modal = document.getElementById(btn.dataset.openModal);
        if (modal) modal.classList.remove('hidden');
      });
    });
    $$('[data-close-modal]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const modal = document.getElementById(btn.dataset.closeModal);
        if (modal) modal.classList.add('hidden');
      });
    });
    $$('.modal').forEach((modal) => {
      modal.addEventListener('click', (event) => {
        if (event.target === modal) modal.classList.add('hidden');
      });
    });
  }

  function initCounters() {
    const counters = $$('[data-counter]');
    if (!counters.length) return;
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        const target = Number(el.dataset.counter || 0);
        let current = 0;
        const duration = 1400;
        const start = performance.now();
        function tick(now) {
          const progress = Math.min((now - start) / duration, 1);
          current = Math.floor(target * (1 - Math.pow(1 - progress, 3)));
          el.textContent = current.toLocaleString();
          if (progress < 1) requestAnimationFrame(tick);
          else el.textContent = target.toLocaleString();
        }
        requestAnimationFrame(tick);
        observer.unobserve(el);
      });
    }, { threshold: 0.3 });
    counters.forEach((counter) => observer.observe(counter));
  }

  function optionForMarket(market) {
    return (window.featureOptions && window.featureOptions[market]) || {};
  }

  function renderCards(container, items, targetInputId, cardClass, iconMapper) {
    if (!container) return;
    container.innerHTML = '';
    items.forEach((item) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = cardClass;
      button.dataset.target = targetInputId;
      button.dataset.value = item;
      const icon = iconMapper ? iconMapper(item) : '';
      button.innerHTML = `${icon ? `<span class="fuel-icon">${icon}</span>` : ''}<strong>${item}</strong>`;
      button.addEventListener('click', () => {
        $$(`[data-target="${targetInputId}"]`).forEach((x) => x.classList.remove('active'));
        button.classList.add('active');
        const target = document.getElementById(targetInputId);
        if (target) target.value = item;
      });
      container.appendChild(button);
    });
  }

  async function loadBrands(market) {
    try {
      const response = await fetch(`/api/brands?country=${encodeURIComponent(market)}`);
      return await response.json();
    } catch (error) {
      return optionForMarket(market).brands || [];
    }
  }

  async function loadModels(market, brand) {
    try {
      const response = await fetch(`/api/models/${encodeURIComponent(brand)}?country=${encodeURIComponent(market)}`);
      return await response.json();
    } catch (error) {
      const maps = optionForMarket(market).brand_models || {};
      return maps[brand] || [];
    }
  }

  function fillSelect(select, items, placeholder) {
    if (!select) return;
    select.innerHTML = `<option value="">${placeholder}</option>`;
    items.forEach((item) => {
      const opt = document.createElement('option');
      opt.value = item;
      opt.textContent = item;
      select.appendChild(opt);
    });
  }

  async function renderBrandCarousel(market) {
  const carousel = $('#brandCarousel');
  if (!carousel) return;

  const brandLogoMap = {
    changan: 'changan.png',
    dfsk: 'dfsk.png',
    honda: 'honda.png',
    hyundai: 'hyundai.png',
    kia: 'kia.png',
    mg: 'mg.png',
    proton: 'proton.png',
    suzuki: 'suzuki.png',
    toyota: 'toyota.png'
  };

  function getBrandSlug(brand) {
    return String(brand || '')
      .toLowerCase()
      .trim()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '');
  }

  function getBrandInitials(brand) {
    return String(brand || '')
      .split(/\s+/)
      .map((word) => word[0])
      .join('')
      .slice(0, 2)
      .toUpperCase();
  }

  carousel.innerHTML = '<div class="text-slate-400">Loading brands...</div>';

  const brands = await loadBrands(market);
  carousel.innerHTML = '';

  brands.forEach((brand) => {
    const slug = getBrandSlug(brand);
    const logoFile = brandLogoMap[slug] || `${slug}.png`;
    const logoPath = `/static/images/brands/${logoFile}`;
    const initials = getBrandInitials(brand);

    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'brand-card';

    card.innerHTML = `
      <div class="brand-logo">
        <img
          src="${logoPath}"
          alt="${brand} logo"
          class="brand-logo-img"
        >
        <span class="brand-logo-fallback hidden">${initials}</span>
      </div>
      <strong>${brand}</strong>
      <p class="mt-2 text-xs text-slate-400">Tap to load models</p>
    `;

    const logoImg = $('.brand-logo-img', card);
    const fallback = $('.brand-logo-fallback', card);

    if (logoImg && fallback) {
      logoImg.addEventListener('error', () => {
        logoImg.classList.add('hidden');
        fallback.classList.remove('hidden');
      });
    }

    card.addEventListener('click', async () => {
      $$('.brand-card', carousel).forEach((el) => el.classList.remove('active'));
      card.classList.add('active');

      $('#brandInput').value = brand;
      $('#brandError')?.classList.add('hidden');

      const models = await loadModels(market, brand);
      fillSelect(
        $('#modelSelect'),
        models,
        models.length ? 'Select model' : 'No model found - type manually unavailable'
      );
    });

    carousel.appendChild(card);
  });
}

  function initPredictionPage() {
    const form = $('#predictionForm');
    const marketSection = $('#marketSection');
    const formSection = $('#formSection');
    if (!form || !marketSection || !formSection) return;

    $$('.market-card').forEach((card) => {
      card.addEventListener('click', async () => {
        $$('.market-card').forEach((x) => x.classList.remove('active'));
        card.classList.add('active');
        const market = card.dataset.market;
        $('#countryInput').value = market;
        formSection.classList.remove('hidden');
        formSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

        const options = optionForMarket(market);
        fillSelect($('#citySelect'), options.cities || [], 'Select city');
        renderCards($('#fuelCards'), options.fuel_types || ['Petrol', 'Diesel', 'Hybrid', 'Electric', 'CNG'], 'fuelInput', 'fuel-card', (item) => fuelIcons[item] || '🚘');
        renderCards($('#transmissionCards'), options.transmissions || ['Automatic', 'Manual'], 'transmissionInput', 'select-card');
        renderCards($('#assemblyCards'), options.assembly_types || ['Local', 'Imported'], 'assemblyInput', 'select-card');
        $('#brandInput').value = '';
        fillSelect($('#modelSelect'), [], 'Select brand first');
        await renderBrandCarousel(market);
      });
    });

    $$('.color-choice').forEach((btn) => {
      btn.addEventListener('click', () => {
        $$('.color-choice').forEach((x) => x.classList.remove('active'));
        btn.classList.add('active');
        $('#colorInput').value = btn.dataset.color;
        const text = $('#selectedColorText');
        if (text) text.textContent = `Selected color: ${btn.dataset.color}`;
      });
    });

    $$('.select-card[data-target="conditionInput"]').forEach((btn) => {
      btn.addEventListener('click', () => {
        $$('.select-card[data-target="conditionInput"]').forEach((x) => x.classList.remove('active'));
        btn.classList.add('active');
        $('#conditionInput').value = btn.dataset.value;
      });
    });

    const imageInput = $('#imageInput');
    const imagePreview = $('#imagePreview');
    if (imageInput && imagePreview) {
      imageInput.addEventListener('change', () => {
        const file = imageInput.files[0];
        if (!file) return;
        imagePreview.src = URL.createObjectURL(file);
        imagePreview.classList.remove('hidden');
      });
    }

    form.addEventListener('submit', (event) => {
      const errors = [];
      if (!$('#countryInput').value) errors.push('Please select your country / market.');
      if (!$('#brandInput').value) errors.push('Please select a car brand.');
      if (!$('#modelSelect').value) errors.push('Please select a car model.');
      ['fuelInput', 'transmissionInput', 'assemblyInput'].forEach((id) => {
        if (!document.getElementById(id).value) errors.push('Please complete all visual selector fields.');
      });
      if (errors.length) {
        event.preventDefault();
        alert([...new Set(errors)].join('\n'));
      }
    });
  }

  function initInsightsPage() {
    if (!window.metricsData) return;
    const tabs = $$('.insight-tab');
    const empty = $('#insightEmpty');
    const content = $('#insightContent');

    function percentage(value) {
      return `${((Number(value) || 0) * 100).toFixed(2)}%`;
    }
    function money(value) {
      return Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 0 });
    }
    function render(market) {
      const data = window.metricsData[market] || {};
      if (!data.best_regression_model) {
        empty?.classList.remove('hidden');
        content?.classList.add('hidden');
        return;
      }
      empty?.classList.add('hidden');
      content?.classList.remove('hidden');
      $('#metricBestModel').textContent = data.best_regression_model;
      $('#metricR2').textContent = percentage(data.best_r2_score);
      $('#metricRows').textContent = Number(data.rows_after_cleaning || 0).toLocaleString();
      $('#metricBrands').textContent = `${data.number_of_brands || 0} / ${data.number_of_models || 0}`;

      const tbody = $('#regressionTable');
      tbody.innerHTML = '';
      (data.regression_models || []).forEach((row) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${row.model}</td><td>${percentage(row.r2_score)}</td><td>${money(row.mae)}</td><td>${money(row.rmse)}</td>`;
        tbody.appendChild(tr);
      });

      const cls = data.logistic_regression || {};
      $('#clsAccuracy').textContent = percentage(cls.accuracy);
      $('#clsPrecision').textContent = percentage(cls.precision_weighted);
      $('#clsRecall').textContent = percentage(cls.recall_weighted);
      $('#clsF1').textContent = percentage(cls.f1_weighted);

      const features = $('#featuresUsed');
      features.innerHTML = '';
      (data.features_used || []).forEach((f) => {
        const span = document.createElement('span');
        span.className = 'badge';
        span.textContent = f.replaceAll('_', ' ');
        features.appendChild(span);
      });
    }

    tabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        tabs.forEach((x) => x.classList.remove('active'));
        tab.classList.add('active');
        render(tab.dataset.market);
      });
    });
    render(tabs[0]?.dataset.market || 'pakistan');
  }

  document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initMobileMenu();
    initModals();
    initCounters();
    initPredictionPage();
    initInsightsPage();
  });
}());
