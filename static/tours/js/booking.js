(() => {
  const persons = document.querySelector('#id_persons');
  const totalNode = document.querySelector('#summary-total');
  const personsNode = document.querySelector('#summary-persons');
  const discountNode = document.querySelector('#summary-discount');
  const advanceNode = document.querySelector('#summary-advance');
  if (!persons || !totalNode || !personsNode) return;
  const price = Number(window.packagePrice) || 0;
  const groupPrices = window.packageGroupPrices || {};
  const formatINR = (amount) => new Intl.NumberFormat('en-IN', {
    style: 'currency', currency: 'INR', maximumFractionDigits: 0,
  }).format(amount);
  const update = () => {
    const count = Math.max(1, Number(persons.value) || 1);
    const gross = Number(groupPrices[count]) || price * count;
    const points = document.querySelector('#id_points_to_redeem');
    const advance = document.querySelector('#id_advance_amount');
    const discount = Math.min(gross, Math.max(0, Number(points?.value) || 0));
    personsNode.textContent = count;
    totalNode.textContent = formatINR(gross - discount);
    if (discountNode) discountNode.textContent = formatINR(discount);
    if (advanceNode) advanceNode.textContent = formatINR(Math.max(0, Number(advance?.value) || 0));
  };
  [persons, document.querySelector('#id_points_to_redeem'), document.querySelector('#id_advance_amount')].forEach((input) => {
    input?.addEventListener('input', update);
  });
  update();
  const paymentType = document.querySelector('#id_payment_type');
  const months = document.querySelector('#id_emi_months');
  const rate = document.querySelector('#id_annual_interest_rate');
  const toggleEmi = () => {
    const show = paymentType && paymentType.value === 'emi';
    [months, rate, document.querySelector('#id_advance_amount')].forEach((input) => {
      const wrapper = input?.closest('label');
      if (wrapper) wrapper.hidden = !show;
      if (input) input.required = show && input.id === 'id_emi_months';
    });
  };
  paymentType?.addEventListener('change', toggleEmi);
  toggleEmi();
})();
