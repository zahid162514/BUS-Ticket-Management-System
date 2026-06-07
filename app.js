const STORAGE_KEY = "routecraft-transit-desk.v1";
const ROWS = 4;
const COLS = 4;

const DEFAULT_ROUTES = [
  { bus_id: "B001", arrival: "9:00 AM", departure: "6:00 PM", source: "Delhi", destination: "Mumbai", fare: 500 },
  { bus_id: "B002", arrival: "2:00 PM", departure: "11:00 PM", source: "Delhi", destination: "Bangalore", fare: 600 },
  { bus_id: "B003", arrival: "8:00 PM", departure: "6:00 AM", source: "Mumbai", destination: "Chennai", fare: 700 },
];

const uiState = {
  selectedBusId: null,
  selectedSeat: null,
  bookingSearch: "",
  isSubmitting: false,
  attemptedSubmit: false,
  touched: {
    name: false,
    phone: false,
    seat: false,
  },
};

const elements = {
  routeList: document.getElementById("routeList"),
  metricsGrid: document.getElementById("metricsGrid"),
  routeSummary: document.getElementById("routeSummary"),
  seatMap: document.getElementById("seatMap"),
  bookingForm: document.getElementById("bookingForm"),
  nameInput: document.getElementById("nameInput"),
  phoneInput: document.getElementById("phoneInput"),
  selectedSeatLabel: document.getElementById("selectedSeatLabel"),
  selectionHint: document.getElementById("selectionHint"),
  nameMessage: document.getElementById("nameMessage"),
  phoneMessage: document.getElementById("phoneMessage"),
  seatMessage: document.getElementById("seatMessage"),
  bookTicketButton: document.getElementById("bookTicketButton"),
  bookingTableBody: document.getElementById("bookingTableBody"),
  bookingSearchInput: document.getElementById("bookingSearchInput"),
  activityList: document.getElementById("activityList"),
  dataHints: document.getElementById("dataHints"),
  focusTitle: document.getElementById("focusTitle"),
  focusMeta: document.getElementById("focusMeta"),
  focusStats: document.getElementById("focusStats"),
  saveSnapshotButton: document.getElementById("saveSnapshotButton"),
  exportButton: document.getElementById("exportButton"),
  importButton: document.getElementById("importButton"),
  resetButton: document.getElementById("resetButton"),
  importInput: document.getElementById("importInput"),
  clearSelectionButton: document.getElementById("clearSelectionButton"),
  toastRegion: document.getElementById("toastRegion"),
};

let state = loadState();

initializeApp();

function initializeApp() {
  uiState.selectedBusId = state.buses[0]?.bus_id || null;
  bindEvents();
  render();
  showToast("RouteCraft is ready in the browser.", "info");
}

function bindEvents() {
  elements.bookingForm.addEventListener("submit", handleBookingSubmit);
  elements.bookingSearchInput.addEventListener("input", handleBookingSearch);
  elements.saveSnapshotButton.addEventListener("click", saveSnapshot);
  elements.exportButton.addEventListener("click", exportStateAsJson);
  elements.importButton.addEventListener("click", () => elements.importInput.click());
  elements.importInput.addEventListener("change", importStateFromFile);
  elements.resetButton.addEventListener("click", resetBoard);
  elements.clearSelectionButton.addEventListener("click", clearSeatSelection);

  elements.nameInput.addEventListener("input", () => handleFieldInput("name"));
  elements.nameInput.addEventListener("blur", () => handleFieldBlur("name"));
  elements.phoneInput.addEventListener("input", () => handleFieldInput("phone"));
  elements.phoneInput.addEventListener("blur", () => handleFieldBlur("phone"));
}

function handleFieldInput() {
  renderFormState();
}

function handleFieldBlur(fieldName) {
  uiState.touched[fieldName] = true;
  renderFormState();
}

function createDefaultState() {
  return {
    buses: DEFAULT_ROUTES.map((route) => ({
      ...route,
      seats: Array.from({ length: ROWS }, () => Array(COLS).fill(false)),
      booked_seats: [],
    })),
    passengers: [],
    history: [
      {
        timestamp: new Date().toISOString(),
        title: "Board prepared",
        detail: "Loaded the original three-route starter board.",
        tone: "info",
      },
    ],
  };
}

function loadState() {
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return createDefaultState();
  }

  try {
    return normalizeState(JSON.parse(raw));
  } catch (error) {
    console.error(error);
    return createDefaultState();
  }
}

function normalizeState(input) {
  const fallback = createDefaultState();
  if (!input || !Array.isArray(input.buses)) {
    return fallback;
  }

  const buses = input.buses.map(normalizeBus).filter(Boolean);
  if (!buses.length) {
    return fallback;
  }

  const passengers = Array.isArray(input.passengers)
    ? input.passengers.map((passenger) => normalizePassenger(passenger, buses)).filter(Boolean)
    : [];

  fillMissingPassengerRecords(passengers, buses);

  return {
    buses,
    passengers,
    history: normalizeHistory(input.history),
  };
}

function normalizeBus(bus) {
  if (!bus || !bus.bus_id || !bus.source || !bus.destination) {
    return null;
  }

  const normalizedSeats = Array.from({ length: ROWS }, (_, rowIndex) =>
    Array.from({ length: COLS }, (_, colIndex) => {
      const row = Array.isArray(bus.seats) ? bus.seats[rowIndex] : null;
      return Boolean(Array.isArray(row) ? row[colIndex] : false);
    })
  );

  const bookedSeats = Array.isArray(bus.booked_seats)
    ? bus.booked_seats.map((entry) => normalizeBookedSeat(entry)).filter(Boolean)
    : [];

  for (const seat of bookedSeats) {
    normalizedSeats[seat.row][seat.col] = true;
  }

  return {
    bus_id: String(bus.bus_id),
    arrival: String(bus.arrival || ""),
    departure: String(bus.departure || ""),
    source: String(bus.source),
    destination: String(bus.destination),
    fare: Number(bus.fare || 0),
    seats: normalizedSeats,
    booked_seats: bookedSeats,
  };
}

function normalizeBookedSeat(entry) {
  if (!entry) {
    return null;
  }

  const row = Number(entry.row);
  const col = Number(entry.col);

  if (!isSeatInBounds(row, col)) {
    return null;
  }

  return {
    row,
    col,
    name: String(entry.name || ""),
    phone: String(entry.phone || ""),
    booking_time: String(entry.booking_time || new Date().toISOString()),
  };
}

function normalizePassenger(passenger, buses) {
  if (!passenger || !passenger.name || !passenger.bus_assigned) {
    return null;
  }

  const seatRow = Number(passenger.seat_row);
  const seatCol = Number(passenger.seat_col);

  if (!isSeatInBounds(seatRow, seatCol)) {
    return null;
  }

  const bus = buses.find((item) => item.bus_id === String(passenger.bus_assigned));
  if (!bus) {
    return null;
  }

  bus.seats[seatRow][seatCol] = true;
  if (!bus.booked_seats.some((entry) => entry.row === seatRow && entry.col === seatCol)) {
    bus.booked_seats.push({
      row: seatRow,
      col: seatCol,
      name: String(passenger.name || ""),
      phone: String(passenger.phone || ""),
      booking_time: new Date().toISOString(),
    });
  }

  return {
    name: String(passenger.name),
    seat_row: seatRow,
    seat_col: seatCol,
    bus_assigned: String(passenger.bus_assigned),
    phone: String(passenger.phone || ""),
  };
}

function fillMissingPassengerRecords(passengers, buses) {
  for (const bus of buses) {
    for (const bookedSeat of bus.booked_seats) {
      const exists = passengers.some(
        (passenger) =>
          passenger.bus_assigned === bus.bus_id &&
          passenger.seat_row === bookedSeat.row &&
          passenger.seat_col === bookedSeat.col
      );

      if (!exists) {
        passengers.push({
          name: bookedSeat.name || "Guest Passenger",
          seat_row: bookedSeat.row,
          seat_col: bookedSeat.col,
          bus_assigned: bus.bus_id,
          phone: bookedSeat.phone || "",
        });
      }
    }
  }
}

function normalizeHistory(history) {
  if (!Array.isArray(history)) {
    return [];
  }

  return history
    .map((entry) => ({
      timestamp: String(entry.timestamp || new Date().toISOString()),
      title: String(entry.title || "Activity"),
      detail: String(entry.detail || ""),
      tone: ["info", "success", "warning", "error"].includes(entry.tone) ? entry.tone : "info",
    }))
    .slice(-16);
}

function persistState() {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function saveSnapshot() {
  persistState();
  pushHistory("Snapshot saved", "Stored the current board in this browser.", "success");
  render();
  showToast("Current board saved in the browser.", "success");
}

function exportStateAsJson() {
  const payload = {
    buses: state.buses,
    passengers: state.passengers,
    history: state.history,
  };

  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `routecraft-data-${formatDateStamp(new Date())}.json`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);

  pushHistory("Exported JSON", "Downloaded a portable snapshot of the current reservation board.", "info");
  render();
  showToast("Exported the current board as JSON.", "success");
}

async function importStateFromFile(event) {
  const file = event.target.files?.[0];
  if (!file) {
    return;
  }

  try {
    const content = await file.text();
    const parsed = JSON.parse(content);
    state = normalizeState(parsed);
    uiState.selectedBusId = state.buses[0]?.bus_id || null;
    uiState.selectedSeat = null;
    resetFormUiState();
    elements.bookingForm.reset();
    pushHistory("Imported board", `Loaded reservation data from ${file.name}.`, "success");
    persistState();
    render();
    showToast(`Imported data from ${file.name}.`, "success");
  } catch (error) {
    console.error(error);
    showToast("That file could not be read as reservation JSON.", "error");
  } finally {
    event.target.value = "";
  }
}

function resetBoard() {
  const confirmed = window.confirm(
    "Reset the board back to the original three routes and clear all current browser reservations?"
  );

  if (!confirmed) {
    return;
  }

  state = createDefaultState();
  uiState.selectedBusId = state.buses[0]?.bus_id || null;
  uiState.selectedSeat = null;
  resetFormUiState();
  elements.bookingForm.reset();
  pushHistory("Board reset", "Returned the reservation board to the original three routes.", "warning");
  persistState();
  render();
  showToast("Route board reset to its starter state.", "warning");
}

function handleBookingSearch(event) {
  uiState.bookingSearch = event.target.value.trim().toLowerCase();
  renderManifest();
}

function handleBookingSubmit(event) {
  event.preventDefault();

  uiState.attemptedSubmit = true;
  uiState.touched.name = true;
  uiState.touched.phone = true;
  uiState.touched.seat = true;
  renderFormState();

  const validation = getValidationState();
  if (!validation.isValid || uiState.isSubmitting) {
    showToast("Complete the booking fields and select an open seat before submitting.", "warning");
    return;
  }

  const selectedBus = validation.selectedBus;
  const { row, col } = uiState.selectedSeat;
  if (selectedBus.seats[row][col]) {
    showToast(`Seat ${formatSeat(row, col)} is already booked.`, "error");
    return;
  }

  uiState.isSubmitting = true;
  renderFormState();

  selectedBus.seats[row][col] = true;
  selectedBus.booked_seats.push({
    row,
    col,
    name: validation.name,
    phone: validation.phone,
    booking_time: new Date().toISOString(),
  });

  state.passengers.push({
    name: validation.name,
    seat_row: row,
    seat_col: col,
    bus_assigned: selectedBus.bus_id,
    phone: validation.phone,
  });

  pushHistory(
    "Ticket booked",
    `${validation.name} claimed seat ${formatSeat(row, col)} on ${selectedBus.source} to ${selectedBus.destination}.`,
    "success"
  );

  uiState.isSubmitting = false;
  uiState.selectedSeat = null;
  resetFormUiState();
  elements.bookingForm.reset();
  persistState();
  render();
  showToast(`Booked ${formatSeat(row, col)} for ${validation.name}.`, "success");
}

function cancelBooking(busId, row, col) {
  const bus = state.buses.find((item) => item.bus_id === busId);
  if (!bus || !isSeatInBounds(row, col) || !bus.seats[row][col]) {
    showToast("That booking could not be found anymore.", "error");
    return;
  }

  const passenger = state.passengers.find(
    (entry) => entry.bus_assigned === busId && entry.seat_row === row && entry.seat_col === col
  );

  const confirmed = window.confirm(
    `Cancel ${passenger?.name || "this booking"} on ${bus.bus_id} seat ${formatSeat(row, col)}?`
  );

  if (!confirmed) {
    return;
  }

  bus.seats[row][col] = false;
  bus.booked_seats = bus.booked_seats.filter((entry) => !(entry.row === row && entry.col === col));
  state.passengers = state.passengers.filter(
    (entry) => !(entry.bus_assigned === busId && entry.seat_row === row && entry.seat_col === col)
  );

  if (
    uiState.selectedSeat &&
    uiState.selectedBusId === busId &&
    uiState.selectedSeat.row === row &&
    uiState.selectedSeat.col === col
  ) {
    uiState.selectedSeat = null;
  }

  pushHistory(
    "Booking canceled",
    `${passenger?.name || "A passenger"} was removed from seat ${formatSeat(row, col)} on ${bus.source} to ${bus.destination}.`,
    "warning"
  );

  persistState();
  render();
  showToast(`Canceled seat ${formatSeat(row, col)} on ${bus.bus_id}.`, "warning");
}

function clearSeatSelection() {
  uiState.selectedSeat = null;
  uiState.touched.seat = false;
  render();
}

function resetFormUiState() {
  uiState.attemptedSubmit = false;
  uiState.touched.name = false;
  uiState.touched.phone = false;
  uiState.touched.seat = false;
}

function getSelectedBus() {
  if (!uiState.selectedBusId) {
    return null;
  }
  return state.buses.find((bus) => bus.bus_id === uiState.selectedBusId) || null;
}

function getBookedSeatCount(bus) {
  return bus.seats.flat().filter(Boolean).length;
}

function getSystemMetrics() {
  const totalSeats = state.buses.length * ROWS * COLS;
  const bookedSeats = state.buses.reduce((count, bus) => count + getBookedSeatCount(bus), 0);
  const openSeats = totalSeats - bookedSeats;
  const loadFactor = totalSeats ? Math.round((bookedSeats / totalSeats) * 100) : 0;

  return [
    {
      label: "Active Routes",
      value: state.buses.length,
      note: "Original route board preserved for browser operations.",
      tone: "primary",
      icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 17h16M6 17V9a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8M9 17V7m6 10V7" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
      label: "Open Seats",
      value: openSeats,
      note: `${ROWS * COLS} seats per route remain compatible with the original layout.`,
      tone: "success",
      icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 6h8M8 12h8M8 18h5M5 4h14v16H5z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
      label: "Active Bookings",
      value: state.passengers.length,
      note: "Manifest count updates immediately after booking or cancellation.",
      tone: "accent",
      icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 13a4 4 0 1 0-4-4 4 4 0 0 0 4 4Zm-7 7a7 7 0 0 1 14 0" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
    {
      label: "Load Factor",
      value: `${loadFactor}%`,
      note: "A faster way to scan coach utilization across the full board.",
      tone: "warning",
      icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19h16M7 16l3-4 3 2 4-6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    },
  ];
}

function getValidationState() {
  const selectedBus = getSelectedBus();
  const name = elements.nameInput.value.trim();
  const phone = elements.phoneInput.value.trim();
  const phonePattern = /^[0-9+\-()\s]{6,25}$/;

  let nameError = "";
  let phoneError = "";
  let seatError = "";

  if (!name) {
    nameError = "Passenger name is required.";
  } else if (name.length < 2) {
    nameError = "Use at least 2 characters for the passenger name.";
  }

  if (!phone) {
    phoneError = "Phone number is required.";
  } else if (!phonePattern.test(phone)) {
    phoneError = "Use 6-25 characters with numbers, spaces, plus, dashes, or parentheses.";
  }

  if (!selectedBus) {
    seatError = "Select a route first.";
  } else if (!uiState.selectedSeat) {
    seatError = "Choose an open seat in the coach layout.";
  }

  return {
    selectedBus,
    name,
    phone,
    nameError,
    phoneError,
    seatError,
    isValid: Boolean(selectedBus && !nameError && !phoneError && !seatError && !uiState.isSubmitting),
  };
}

function render() {
  if (!getSelectedBus() && state.buses.length) {
    uiState.selectedBusId = state.buses[0].bus_id;
  }

  renderMetrics();
  renderRoutes();
  renderSummary();
  renderSelectedSeat();
  renderSeatMap();
  renderManifest();
  renderActivity();
  renderDataHints();
  renderFormState();
  persistState();
}

function renderMetrics() {
  const toneMap = {
    primary: "var(--app-primary-soft)",
    success: "var(--app-success-soft)",
    accent: "var(--app-accent-soft)",
    warning: "var(--app-warning-soft)",
  };
  const colorMap = {
    primary: "var(--app-primary)",
    success: "var(--app-success)",
    accent: "var(--app-accent)",
    warning: "#b45309",
  };

  elements.metricsGrid.innerHTML = getSystemMetrics()
    .map(
      (metric) => `
        <article class="metric-card">
          <div class="metric-icon" style="background:${toneMap[metric.tone]};color:${colorMap[metric.tone]}">
            ${metric.icon}
          </div>
          <div>
            <div class="metric-label">${escapeHtml(metric.label)}</div>
            <div class="metric-value">${escapeHtml(String(metric.value))}</div>
            <div class="metric-note">${escapeHtml(metric.note)}</div>
          </div>
        </article>
      `
    )
    .join("");
}

function renderRoutes() {
  const selectedBus = getSelectedBus();

  elements.routeList.innerHTML = state.buses
    .map((bus) => {
      const bookedSeats = getBookedSeatCount(bus);
      const openSeats = ROWS * COLS - bookedSeats;
      const loadFactor = Math.round((bookedSeats / (ROWS * COLS)) * 100);
      const isSelected = selectedBus && selectedBus.bus_id === bus.bus_id;
      const isFull = openSeats === 0;

      return `
        <button
          class="route-card ${isSelected ? "is-selected" : ""} ${isFull ? "is-full" : ""}"
          type="button"
          data-route-id="${escapeHtml(bus.bus_id)}"
          aria-pressed="${isSelected ? "true" : "false"}"
          aria-label="Bus ${escapeHtml(bus.bus_id)}, ${escapeHtml(bus.source)} to ${escapeHtml(bus.destination)}, ${openSeats} seats open, fare ${escapeHtml(String(bus.fare))} rupees"
        >
          <div class="route-topline">
            <div class="route-meta">
              <span class="route-id">${escapeHtml(bus.bus_id)}</span>
              ${isSelected ? '<span class="route-selected-badge">Selected route</span>' : ""}
              ${isFull ? '<span class="route-full-badge">Fully booked</span>' : ""}
            </div>
            <span class="route-price">Rs. ${escapeHtml(String(bus.fare))}</span>
          </div>
          <div class="route-name">${escapeHtml(bus.source)} to ${escapeHtml(bus.destination)}</div>
          <div class="route-helper">${openSeats} open seats ready for assignment</div>
          <div class="route-times">
            <div class="time-chip">
              <span>Arrival</span>
              <strong>${escapeHtml(bus.arrival)}</strong>
            </div>
            <div class="time-chip">
              <span>Departure</span>
              <strong>${escapeHtml(bus.departure)}</strong>
            </div>
          </div>
          <div class="occupancy">
            <div class="occupancy-row">
              <span>${openSeats} seats open</span>
              <span>${loadFactor}% load factor</span>
            </div>
            <div class="occupancy-bar">
              <div class="occupancy-fill" style="width:${loadFactor}%"></div>
            </div>
          </div>
        </button>
      `;
    })
    .join("");

  elements.routeList.querySelectorAll(".route-card").forEach((card) => {
    card.addEventListener("click", () => selectRoute(card.dataset.routeId));
  });
}

function selectRoute(busId) {
  if (!state.buses.some((bus) => bus.bus_id === busId)) {
    return;
  }

  uiState.selectedBusId = busId;
  uiState.selectedSeat = null;
  uiState.touched.seat = false;
  render();
}

function renderSummary() {
  const bus = getSelectedBus();

  if (!bus) {
    elements.routeSummary.innerHTML = '<p class="empty-state">No route is available.</p>';
    elements.focusTitle.textContent = "No route selected";
    elements.focusMeta.textContent = "Load or import a route board to continue.";
    elements.focusStats.innerHTML = "";
    return;
  }

  const openSeats = ROWS * COLS - getBookedSeatCount(bus);
  const selectedSeatLabel = uiState.selectedSeat
    ? formatSeat(uiState.selectedSeat.row, uiState.selectedSeat.col)
    : "Waiting for seat";

  elements.focusTitle.textContent = `${bus.source} to ${bus.destination}`;
  elements.focusMeta.textContent = uiState.selectedSeat
    ? `Seat ${selectedSeatLabel} is selected. Complete the passenger details to finish the booking.`
    : `${openSeats} seats remain open on bus ${bus.bus_id}. Select an open seat to continue.`;

  elements.focusStats.innerHTML = `
    <span class="focus-chip">Bus ${escapeHtml(bus.bus_id)}</span>
    <span class="focus-chip">${escapeHtml(String(openSeats))} open seats</span>
    <span class="focus-chip">${escapeHtml(selectedSeatLabel)}</span>
  `;

  elements.routeSummary.innerHTML = `
    <p class="panel-kicker">Selected Route</p>
    <h3>${escapeHtml(bus.source)} to ${escapeHtml(bus.destination)}</h3>
    <p>Bus ${escapeHtml(bus.bus_id)} is now driving the seat map, fare, and booking form.</p>
    <div class="summary-grid">
      <div class="summary-item">
        <span>Fare</span>
        <strong>Rs. ${escapeHtml(String(bus.fare))}</strong>
      </div>
      <div class="summary-item">
        <span>Open Seats</span>
        <strong>${openSeats} / ${ROWS * COLS}</strong>
      </div>
      <div class="summary-item">
        <span>Arrival</span>
        <strong>${escapeHtml(bus.arrival)}</strong>
      </div>
      <div class="summary-item">
        <span>Departure</span>
        <strong>${escapeHtml(bus.departure)}</strong>
      </div>
    </div>
  `;
}

function renderSelectedSeat() {
  const bus = getSelectedBus();
  const openSeats = bus ? ROWS * COLS - getBookedSeatCount(bus) : 0;

  if (uiState.selectedSeat) {
    const label = formatSeat(uiState.selectedSeat.row, uiState.selectedSeat.col);
    elements.selectedSeatLabel.textContent = label;
    elements.selectedSeatLabel.classList.remove("is-empty");
    elements.selectionHint.textContent = `Seat ${label} is selected and ready to be booked on the active route.`;
    return;
  }

  elements.selectedSeatLabel.textContent = "No seat selected";
  elements.selectedSeatLabel.classList.add("is-empty");
  elements.selectionHint.textContent = bus
    ? `Select one of the ${openSeats} open seats below to enable the Book Ticket action.`
    : "Select a route to unlock the seat map and booking form.";
}

function renderFormState() {
  const validation = getValidationState();

  const showNameError = (uiState.touched.name || uiState.attemptedSubmit) && validation.nameError;
  const showPhoneError = (uiState.touched.phone || uiState.attemptedSubmit) && validation.phoneError;
  const showSeatError = (uiState.touched.seat || uiState.attemptedSubmit) && validation.seatError;

  setFieldState(
    elements.nameInput,
    elements.nameMessage,
    showNameError ? validation.nameError : "Appears in the manifest and exported reservation snapshots.",
    showNameError ? "error" : "default"
  );

  setFieldState(
    elements.phoneInput,
    elements.phoneMessage,
    showPhoneError
      ? validation.phoneError
      : "Accepted characters: numbers, spaces, plus, dashes, and parentheses.",
    showPhoneError ? "error" : "default"
  );

  if (!validation.seatError) {
    setMessage(elements.seatMessage, `Seat ${formatSeat(uiState.selectedSeat.row, uiState.selectedSeat.col)} is ready for booking.`, "success");
  } else if (showSeatError) {
    setMessage(elements.seatMessage, validation.seatError, "error");
  } else {
    setMessage(
      elements.seatMessage,
      validation.selectedBus ? "Pick an open seat to enable booking." : "Select a route to unlock booking.",
      "default"
    );
  }

  elements.bookTicketButton.disabled = !validation.isValid;
  elements.bookTicketButton.setAttribute("aria-disabled", String(!validation.isValid));
  elements.bookTicketButton.textContent = uiState.isSubmitting ? "Booking..." : "Book Ticket";

  elements.clearSelectionButton.disabled = !uiState.selectedSeat;
  elements.clearSelectionButton.setAttribute("aria-disabled", String(!uiState.selectedSeat));
}

function setFieldState(inputElement, messageElement, message, mode) {
  inputElement.classList.toggle("is-invalid", mode === "error");
  inputElement.setAttribute("aria-invalid", mode === "error" ? "true" : "false");
  setMessage(messageElement, message, mode);
}

function setMessage(element, message, mode) {
  element.textContent = message;
  element.classList.remove("is-error", "is-success");
  if (mode === "error") {
    element.classList.add("is-error");
  }
  if (mode === "success") {
    element.classList.add("is-success");
  }
}

function renderSeatMap() {
  const bus = getSelectedBus();
  if (!bus) {
    elements.seatMap.innerHTML = '<div class="empty-state">No route selected yet.</div>';
    return;
  }

  const seatsMarkup = [];

  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) {
      if (col === 2) {
        seatsMarkup.push('<div class="aisle" aria-hidden="true"></div>');
      }

      const booked = bus.seats[row][col];
      const selected = uiState.selectedSeat && uiState.selectedSeat.row === row && uiState.selectedSeat.col === col;
      const statusLabel = booked ? "Booked" : selected ? "Selected" : "Open";
      const classNames = ["seat-button"];

      if (booked) {
        classNames.push("is-booked");
      }
      if (selected) {
        classNames.push("is-selected");
      }

      seatsMarkup.push(`
        <button
          class="${classNames.join(" ")}"
          type="button"
          data-row="${row}"
          data-col="${col}"
          ${booked ? "disabled" : ""}
          aria-pressed="${selected ? "true" : "false"}"
          aria-label="Seat ${formatSeat(row, col)}, ${statusLabel.toLowerCase()}"
          aria-disabled="${booked ? "true" : "false"}"
        >
          <strong>${formatSeat(row, col)}</strong>
          <small>${statusLabel}</small>
        </button>
      `);
    }
  }

  elements.seatMap.innerHTML = seatsMarkup.join("");

  elements.seatMap.querySelectorAll(".seat-button").forEach((button) => {
    if (button.disabled) {
      return;
    }

    button.addEventListener("click", () => {
      uiState.selectedSeat = {
        row: Number(button.dataset.row),
        col: Number(button.dataset.col),
      };
      uiState.touched.seat = true;
      render();
    });
  });
}

function renderManifest() {
  const hasSearch = Boolean(uiState.bookingSearch);
  const bookings = state.passengers
    .slice()
    .sort((a, b) => a.name.localeCompare(b.name))
    .filter((passenger) => {
      if (!hasSearch) {
        return true;
      }

      const bus = state.buses.find((entry) => entry.bus_id === passenger.bus_assigned);
      const haystack = [
        passenger.name,
        passenger.phone,
        passenger.bus_assigned,
        formatSeat(passenger.seat_row, passenger.seat_col),
        bus ? `${bus.source} ${bus.destination}` : "",
      ]
        .join(" ")
        .toLowerCase();

      return haystack.includes(uiState.bookingSearch);
    });

  if (!bookings.length) {
    elements.bookingTableBody.innerHTML = `
      <tr>
        <td colspan="6" class="empty-state">
          <div class="empty-state-card">
            <div class="empty-state-icon">+</div>
            <strong>${hasSearch ? "No bookings match that search." : "No bookings yet."}</strong>
            <p>${
              hasSearch
                ? "Try a different passenger name, route, bus ID, or seat label."
                : "Select a route, choose a seat, and add passenger details to create the first booking."
            }</p>
          </div>
        </td>
      </tr>
    `;
    return;
  }

  elements.bookingTableBody.innerHTML = bookings
    .map((passenger) => {
      const bus = state.buses.find((entry) => entry.bus_id === passenger.bus_assigned);
      const seatLabel = formatSeat(passenger.seat_row, passenger.seat_col);

      return `
        <tr>
          <td class="manifest-passenger">${escapeHtml(passenger.name)}</td>
          <td>${escapeHtml(passenger.bus_assigned)}</td>
          <td><span class="manifest-seat">${escapeHtml(seatLabel)}</span></td>
          <td class="manifest-route">${escapeHtml(bus ? `${bus.source} to ${bus.destination}` : passenger.bus_assigned)}</td>
          <td>${escapeHtml(passenger.phone || "-")}</td>
          <td>
            <button
              class="manifest-action manifest-action-danger"
              type="button"
              data-bus-id="${escapeHtml(passenger.bus_assigned)}"
              data-row="${passenger.seat_row}"
              data-col="${passenger.seat_col}"
              aria-label="Cancel booking for ${escapeHtml(passenger.name)} on seat ${escapeHtml(seatLabel)}"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 7h12M9 7V5h6v2M8 7l1 12h6l1-12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
              <span>Cancel</span>
            </button>
          </td>
        </tr>
      `;
    })
    .join("");

  elements.bookingTableBody.querySelectorAll(".manifest-action").forEach((button) => {
    button.addEventListener("click", () => {
      cancelBooking(button.dataset.busId, Number(button.dataset.row), Number(button.dataset.col));
    });
  });
}

function renderActivity() {
  if (!state.history.length) {
    elements.activityList.innerHTML = '<div class="empty-state">No activity has been logged yet.</div>';
    return;
  }

  elements.activityList.innerHTML = state.history
    .slice(-8)
    .reverse()
    .map(
      (entry) => `
        <article class="activity-item">
          <div class="activity-dot ${getToneClass(entry.tone)}"></div>
          <div>
            <strong>${escapeHtml(entry.title)}</strong>
            <p>${escapeHtml(entry.detail)}</p>
            <p>${escapeHtml(formatTimestamp(entry.timestamp))}</p>
          </div>
        </article>
      `
    )
    .join("");
}

function renderDataHints() {
  const selectedBus = getSelectedBus();
  const bookedSeats = state.buses.reduce((count, bus) => count + getBookedSeatCount(bus), 0);
  elements.dataHints.innerHTML = `
    <div class="mini-stat">
      <span>Selected bus</span>
      <strong>${escapeHtml(selectedBus ? selectedBus.bus_id : "--")}</strong>
    </div>
    <div class="mini-stat">
      <span>Booked seat records</span>
      <strong>${escapeHtml(String(bookedSeats))}</strong>
    </div>
    <div class="mini-stat">
      <span>Browser storage key</span>
      <strong>${escapeHtml(STORAGE_KEY)}</strong>
    </div>
  `;
}

function pushHistory(title, detail, tone) {
  state.history.push({
    timestamp: new Date().toISOString(),
    title,
    detail,
    tone,
  });
  state.history = state.history.slice(-16);
}

function showToast(message, tone = "info") {
  const toast = document.createElement("div");
  const toneTitleMap = {
    info: "Info",
    success: "Success",
    warning: "Warning",
    error: "Error",
  };

  toast.className = `toast toast-${tone}`;
  toast.setAttribute("role", tone === "error" ? "alert" : "status");
  toast.innerHTML = `<strong>${toneTitleMap[tone]}</strong><span>${escapeHtml(message)}</span>`;
  elements.toastRegion.appendChild(toast);

  window.setTimeout(() => {
    toast.remove();
  }, 3600);
}

function getToneClass(tone) {
  if (tone === "success") {
    return "is-success";
  }
  if (tone === "warning") {
    return "is-warning";
  }
  if (tone === "error") {
    return "is-error";
  }
  return "";
}

function isSeatInBounds(row, col) {
  return row >= 0 && row < ROWS && col >= 0 && col < COLS;
}

function formatSeat(row, col) {
  return `${String.fromCharCode(65 + row)}${col + 1}`;
}

function formatTimestamp(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "Unknown time";
  }

  return new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function formatDateStamp(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${year}${month}${day}-${hours}${minutes}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
