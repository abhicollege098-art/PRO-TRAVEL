(() => {
  const principalInput = document.querySelector('#emi-principal');
  const advanceInput = document.querySelector('#emi-advance');
  const monthsInput = document.querySelector('#emi-months');
  const rateInput = document.querySelector('#emi-rate');
  const schedule = document.querySelector('#emi-schedule');
  if (!principalInput || !advanceInput || !monthsInput || !rateInput || !schedule) return;

  const formatINR = (amount) => new Intl.NumberFormat('en-IN', {
    style: 'currency', currency: 'INR', maximumFractionDigits: 2,
  }).format(amount);

  const update = () => {
    const principal = Math.max(0, Number(principalInput.value) || 0);
    const advance = Math.min(principal, Math.max(0, Number(advanceInput.value) || 0));
    const months = Math.min(60, Math.max(1, Number(monthsInput.value) || 1));
    const annualRate = Math.min(36, Math.max(0, Number(rateInput.value) || 0));
    const financed = principal - advance;
    const monthlyRate = annualRate / 1200;
    const factor = (1 + monthlyRate) ** months;
    const emi = financed === 0 ? 0 : monthlyRate === 0
      ? financed / months
      : financed * monthlyRate * factor / (factor - 1);
    document.querySelector('#emi-monthly').textContent = formatINR(emi);
    document.querySelector('#emi-upfront').textContent = formatINR(advance);
    document.querySelector('#emi-total').textContent = formatINR(advance + emi * months);
    document.querySelector('#emi-duration').textContent = `${months} months`;
    document.querySelector('#emi-interest').textContent = `${annualRate}% p.a.`;

    schedule.replaceChildren();
    const firstDue = new Date();
    firstDue.setDate(1);
    firstDue.setMonth(firstDue.getMonth() + 1);
    const preferredDay = new Date().getDate();
    for (let index = 0; index < months; index += 1) {
      const dueDate = new Date(firstDue);
      dueDate.setMonth(firstDue.getMonth() + index);
      const lastDay = new Date(dueDate.getFullYear(), dueDate.getMonth() + 1, 0).getDate();
      dueDate.setDate(Math.min(preferredDay, lastDay));
      const row = document.createElement('tr');
      const values = [
        `#${index + 1}`,
        new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }).format(dueDate),
        formatINR(emi),
      ];
      values.forEach((value) => {
        const cell = document.createElement('td');
        cell.textContent = value;
        row.append(cell);
      });
      schedule.append(row);
    }
  };

  [principalInput, advanceInput, monthsInput, rateInput].forEach((input) => input.addEventListener('input', update));
  document.querySelectorAll('[data-rate]').forEach((button) => {
    button.addEventListener('click', () => {
      rateInput.value = button.dataset.rate;
      update();
    });
  });
  update();
})();
