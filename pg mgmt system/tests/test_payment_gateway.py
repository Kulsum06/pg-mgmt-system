import hashlib
import hmac
import os
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

import app.database as database

_test_database = tempfile.TemporaryDirectory()
database.DB_PATH = os.path.join(_test_database.name, 'payments-test.db')

import web_app


class PaymentGatewayTests(unittest.TestCase):
    def setUp(self):
        web_app.app.config['TESTING'] = True
        self.client = web_app.app.test_client()
        with closing(web_app.get_conn()) as conn:
            conn.execute('DELETE FROM gateway_orders')
            conn.execute(
                "UPDATE payments SET status='Overdue', paid_date=NULL, method=NULL WHERE payment_id=1"
            )
            conn.commit()
        with self.client.session_transaction() as session:
            session.update({'role': 'tenant', 'tenant_id': 1, 'tenant_name': 'Rahul Kumar'})

    def test_invalid_signature_does_not_mark_bill_paid(self):
        with closing(web_app.get_conn()) as conn:
            conn.execute(
                """INSERT INTO gateway_orders
                   (payment_id, tenant_id, gateway_order_id, created_at)
                   VALUES (1, 1, 'order_test', '2026-01-01T00:00:00')"""
            )
            conn.commit()

        with patch.dict(os.environ, {'RAZORPAY_KEY_ID': 'rzp_test_id', 'RAZORPAY_KEY_SECRET': 'test_secret'}):
            response = self.client.post('/tenant/pay/verify', json={
                'razorpay_order_id': 'order_test',
                'razorpay_payment_id': 'pay_test',
                'razorpay_signature': '0' * 64,
            })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            web_app.db_query('SELECT status FROM payments WHERE payment_id=1', one=True)['status'],
            'Overdue',
        )

    def test_captured_payment_marks_bill_paid_and_returns_receipt(self):
        with closing(web_app.get_conn()) as conn:
            conn.execute(
                """INSERT INTO gateway_orders
                   (payment_id, tenant_id, gateway_order_id, created_at)
                   VALUES (1, 1, 'order_test', '2026-01-01T00:00:00')"""
            )
            conn.commit()

        signature = hmac.new(
            b'test_secret',
            b'order_test|pay_test',
            hashlib.sha256,
        ).hexdigest()
        captured_payment = {
            'id': 'pay_test',
            'order_id': 'order_test',
            'amount': 700000,
            'currency': 'INR',
            'status': 'captured',
            'method': 'upi',
        }
        with patch.dict(os.environ, {'RAZORPAY_KEY_ID': 'rzp_test_id', 'RAZORPAY_KEY_SECRET': 'test_secret'}):
            with patch.object(web_app, '_razorpay_api', return_value=captured_payment):
                response = self.client.post('/tenant/pay/verify', json={
                    'razorpay_order_id': 'order_test',
                    'razorpay_payment_id': 'pay_test',
                    'razorpay_signature': signature,
                })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['receipt_url'], '/download_bill/1')
        payment = web_app.db_query(
            'SELECT status, method FROM payments WHERE payment_id=1',
            one=True,
        )
        self.assertEqual(payment['status'], 'Paid')
        self.assertEqual(payment['method'], 'Razorpay (upi)')
        gateway_order = web_app.db_query(
            'SELECT gateway_payment_id, status FROM gateway_orders WHERE payment_id=1',
            one=True,
        )
        self.assertEqual(gateway_order['gateway_payment_id'], 'pay_test')
        self.assertEqual(gateway_order['status'], 'paid')

        receipt = self.client.get(response.json['receipt_url'])
        self.assertEqual(receipt.status_code, 200)
        self.assertEqual(receipt.mimetype, 'application/pdf')
        self.assertIn(b'pay_test', receipt.data)

    def test_order_uses_server_bill_amount_and_is_reused(self):
        order = {'id': 'order_test', 'amount': 700000, 'currency': 'INR'}
        with patch.dict(os.environ, {'RAZORPAY_KEY_ID': 'rzp_test_id', 'RAZORPAY_KEY_SECRET': 'test_secret'}):
            with patch.object(web_app, '_razorpay_api', return_value=order) as api:
                first = self.client.post('/tenant/pay/1/order', json={})
                second = self.client.post('/tenant/pay/1/order', json={})

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json['amount'], 700000)
        self.assertEqual(first.json['order_id'], 'order_test')
        api.assert_called_once()


if __name__ == '__main__':
    unittest.main()
