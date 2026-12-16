// Farmer2Buyer - Frontend JavaScript

document.addEventListener('DOMContentLoaded', function () {

  // ---------- Auto-dismiss alerts after 5 seconds ----------
  const alerts = document.querySelectorAll('.alert.alert-dismissible');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = new bootstrap.Alert(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ---------- Quantity validation for cart / product forms ----------
  const qtyInputs = document.querySelectorAll('input[type="number"][name="quantity"]');
  qtyInputs.forEach(function (input) {
    input.addEventListener('change', function () {
      if (this.value < 1) this.value = 1;
    });
  });

  // ---------- Confirm destructive actions ----------
  const deleteForms = document.querySelectorAll('form.delete-form, form[data-confirm]');
  deleteForms.forEach(function (form) {
    form.addEventListener('submit', function (e) {
      const msg = form.getAttribute('data-confirm') || 'Are you sure you want to delete this item?';
      if (!confirm(msg)) {
        e.preventDefault();
      }
    });
  });

  // ---------- Razorpay payment button handler ----------
  const payBtn = document.getElementById('razorpay-pay-btn');
  if (payBtn) {
    payBtn.addEventListener('click', function (e) {
      const orderId = payBtn.dataset.orderId;
      const keyId = payBtn.dataset.keyId;
      const amount = payBtn.dataset.amount;
      const name = payBtn.dataset.name || 'Farmer2Buyer';
      const description = payBtn.dataset.description || 'Agricultural Products Payment';
      const prefillName = payBtn.dataset.prefillName || '';
      const prefillEmail = payBtn.dataset.prefillEmail || '';
      const prefillContact = payBtn.dataset.prefillContact || '';

      if (!orderId || !keyId) {
        alert('Payment configuration missing.');
        return;
      }

      const options = {
        key: keyId,
        amount: amount, // in paise
        currency: 'INR',
        name: name,
        description: description,
        order_id: orderId,
        handler: function (response) {
          // Submit payment details to verify endpoint
          document.getElementById('razorpay_payment_id').value = response.razorpay_payment_id;
          document.getElementById('razorpay_order_id').value = response.razorpay_order_id;
          document.getElementById('razorpay_signature').value = response.razorpay_signature;
          document.getElementById('verify-payment-form').submit();
        },
        prefill: {
          name: prefillName,
          email: prefillEmail,
          contact: prefillContact
        },
        theme: { color: '#1B5E20' }
      };

      const rzp = new Razorpay(options);
      rzp.open();
      e.preventDefault();
    });
  });

  // ---------- Mobile navbar toggle accessibility ----------
  const navToggle = document.querySelector('.navbar-toggler');
  if (navToggle) {
    navToggle.addEventListener('click', function () {
      document.body.classList.toggle('nav-open');
    });
  }
});

// Format price in Indian Rupees
function formatPrice(value) {
  return '₹' + parseFloat(value).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
}