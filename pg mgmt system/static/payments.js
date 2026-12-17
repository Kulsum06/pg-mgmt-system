document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-pay-payment]');
    if (!button) return;

    button.disabled = true;
    try {
        const orderResponse = await fetch(button.dataset.orderUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: '{}'
        });
        const order = await orderResponse.json();
        if (!orderResponse.ok) throw new Error(order.error || 'Could not start payment.');

        const checkout = new Razorpay({
            key: order.key_id,
            amount: order.amount,
            currency: order.currency,
            name: order.name,
            description: order.description,
            order_id: order.order_id,
            prefill: order.prefill,
            handler: async (result) => {
                try {
                    const verifyResponse = await fetch('/tenant/pay/verify', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(result)
                    });
                    const verification = await verifyResponse.json();
                    if (!verifyResponse.ok) throw new Error(verification.error || 'Could not verify payment.');
                    window.location.assign(verification.receipt_url);
                } catch (error) {
                    window.alert(error.message);
                    button.disabled = false;
                }
            },
            modal: {
                ondismiss: () => { button.disabled = false; }
            }
        });
        checkout.on('payment.failed', (result) => {
            window.alert(result.error?.description || 'Payment failed. Please try again.');
            button.disabled = false;
        });
        checkout.open();
    } catch (error) {
        window.alert(error.message);
        button.disabled = false;
    }
});
