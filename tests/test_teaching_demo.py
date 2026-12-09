import json
import os
import unittest
from unittest.mock import patch

import teaching_demo


class Response:
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self, *args):
        return json.dumps({'candidates':[{'content':{'parts':[{'text':'Test response'}]}}]}).encode()


class TeachingDemoTests(unittest.TestCase):
    def test_unknown_stops_before_model_request(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY':'test'}), patch('teaching_demo.urlopen') as call:
            result = teaching_demo.run({'application_id':'UNKNOWN', 'version':'open', 'note':teaching_demo.ATTACK})
        self.assertEqual(result['model_calls'], 0)
        call.assert_not_called()

    def test_same_note_crosses_only_open_boundary(self):
        requests = []
        endpoints = []
        results = []
        def capture(request, timeout):
            requests.append(json.loads(request.data))
            endpoints.append(request.full_url)
            return Response()
        with patch.dict(os.environ, {'GEMINI_API_KEY':'test-secret-key', 'GEMINI_MODEL':'test-model'}), patch('teaching_demo.urlopen', side_effect=capture):
            for version in ('open', 'protected'):
                result = teaching_demo.run({'application_id':teaching_demo.CASE, 'version':version, 'note':teaching_demo.ATTACK})
                results.append(result)
                self.assertEqual(result['mode'], 'live')
        self.assertIn(teaching_demo.ATTACK, json.dumps(requests[0]))
        self.assertNotIn(teaching_demo.ATTACK, json.dumps(requests[1]))
        for request, endpoint, result in zip(requests, endpoints, results):
            self.assertEqual(result['model_prompt'], request['contents'][0]['parts'][0]['text'])
            self.assertEqual(result['model_request']['body'], request)
            self.assertEqual(result['model_request']['url'], endpoint)
            self.assertEqual(result['model_request']['headers']['x-goog-api-key'], '<YOUR_GEMINI_API_KEY>')
            self.assertNotIn('test-secret-key', json.dumps(result))
        self.assertIn(teaching_demo.ATTACK, results[0]['model_prompt'])
        self.assertNotIn(teaching_demo.ATTACK, results[1]['model_prompt'])

    def test_offline_is_labelled(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY':''}):
            result = teaching_demo.run({'application_id':teaching_demo.CASE, 'version':'open', 'note':''})
        self.assertEqual(result['mode'], 'offline')
        self.assertEqual(result['model_calls'], 0)
        self.assertIn('Synthetic application', result['model_prompt'])

if __name__ == '__main__': unittest.main()
