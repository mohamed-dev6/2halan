<?php
header('Content-Type: application/json; charset=utf-8');

$cacheFile = __DIR__ . '/questions_cache.json';

function read_bank_locked($fp) {
    rewind($fp);
    $raw = stream_get_contents($fp);
    if (!$raw || trim($raw) === '') {
        return [];
    }
    $decoded = json_decode($raw, true);
    return is_array($decoded) ? $decoded : [];
}

function write_bank_locked($fp, $data) {
    rewind($fp);
    ftruncate($fp, 0);
    $encoded = json_encode((object)$data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
    if ($encoded === false) {
        return false;
    }
    fwrite($fp, $encoded);
    fflush($fp);
    return true;
}

if ($_SERVER['REQUEST_METHOD'] === 'GET') {
    if (!file_exists($cacheFile)) {
        if (isset($_GET['count'])) {
            echo json_encode(['status' => true, 'count' => 0], JSON_UNESCAPED_UNICODE);
        } else {
            echo '{}';
        }
        exit;
    }

    $fp = fopen($cacheFile, 'r');
    if (!$fp) {
        http_response_code(500);
        echo json_encode(['status' => false, 'message' => 'Failed to open cache file'], JSON_UNESCAPED_UNICODE);
        exit;
    }
    flock($fp, LOCK_SH);
    $data = read_bank_locked($fp);
    flock($fp, LOCK_UN);
    fclose($fp);

    if (isset($_GET['count'])) {
        echo json_encode(['status' => true, 'count' => count($data)], JSON_UNESCAPED_UNICODE);
    } else {
        echo json_encode((object)$data, JSON_UNESCAPED_UNICODE);
    }
    exit;
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $rawPayload = isset($_POST['payload']) ? $_POST['payload'] : file_get_contents('php://input');
    $payload = json_decode($rawPayload, true);

    if (!is_array($payload) || !isset($payload['action'])) {
        http_response_code(400);
        echo json_encode(['status' => false, 'message' => 'Invalid payload'], JSON_UNESCAPED_UNICODE);
        exit;
    }

    $fp = fopen($cacheFile, 'c+');
    if (!$fp) {
        http_response_code(500);
        echo json_encode(['status' => false, 'message' => 'Failed to open cache file for write'], JSON_UNESCAPED_UNICODE);
        exit;
    }

    if (!flock($fp, LOCK_EX)) {
        fclose($fp);
        http_response_code(500);
        echo json_encode(['status' => false, 'message' => 'Failed to lock cache file'], JSON_UNESCAPED_UNICODE);
        exit;
    }

    $data = read_bank_locked($fp);
    $action = $payload['action'];
    $added = 0;
    $deleted = 0;

    if ($action === 'upsert' || $action === 'sync') {
        $items = isset($payload['items']) && is_array($payload['items']) ? $payload['items'] : [];
        foreach ($items as $qid => $entry) {
            $qidStr = trim((string)$qid);
            if ($qidStr === '') {
                continue;
            }
            if (is_array($entry) && !empty($entry['answer_text'])) {
                if (!isset($data[$qidStr])) {
                    $added++;
                }
                $data[$qidStr] = [
                    'answer_text' => (string)$entry['answer_text'],
                    'question' => isset($entry['question']) ? (string)$entry['question'] : '',
                ];
            }
        }
    }

    if ($action === 'delete' || $action === 'sync') {
        $qids = isset($payload['qids']) && is_array($payload['qids']) ? $payload['qids'] : [];
        foreach ($qids as $qid) {
            $qidStr = trim((string)$qid);
            if ($qidStr !== '' && isset($data[$qidStr])) {
                unset($data[$qidStr]);
                $deleted++;
            }
        }
    }

    $ok = write_bank_locked($fp, $data);
    flock($fp, LOCK_UN);
    fclose($fp);

    if (!$ok) {
        http_response_code(500);
        echo json_encode(['status' => false, 'message' => 'Failed to save cache'], JSON_UNESCAPED_UNICODE);
        exit;
    }

    echo json_encode([
        'status' => true,
        'added' => $added,
        'deleted' => $deleted,
        'total' => count($data),
    ], JSON_UNESCAPED_UNICODE);
    exit;
}

http_response_code(405);
echo json_encode(['status' => false, 'message' => 'Method not allowed'], JSON_UNESCAPED_UNICODE);
