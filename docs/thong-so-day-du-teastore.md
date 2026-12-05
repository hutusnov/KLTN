# Phụ lục thông số cấu hình và phép đo TeaStore

Cập nhật 06/12/2026. Nguồn chính: gói bằng chứng đã hậu kiểm của lượt làm nóng `47402106454`, không phải kiểm kê tài nguyên đang chạy. Thông số khai báo, quan sát thực tế và số đo tiêu thụ được phân biệt; giá trị không thu thập không được suy từ mặc định.

## 1. Máy chủ và cụm Kubernetes

| Thông số | Giá trị |
|---|---|
| Nền tảng / vùng | AWS EC2 / ap-southeast-2 |
| Máy / đĩa | m7i-flex.large; 2 vCPU; 8 GiB RAM danh nghĩa; gp3 30 GiB |
| AMI cấu hình | ami-01e91e94accc42eec |
| Cụm / công cụ | netpolguard-aws; kind v0.28.0; kubectl v1.33.0; Helm v3.19.0 |
| Topology | 1 nút control-plane, 0 worker riêng; ứng dụng và thành phần hệ thống cùng nút |
| Kubernetes / runtime | v1.33.0 / containerd 2.0.2 |
| Hệ điều hành trong nút kind | Debian GNU/Linux 12; amd64; kernel 7.0.0-1014-aws |
| CPU / RAM nút báo cáo | 2 CPU / 7962844 KiB (khoảng 7,59 GiB); capacity và allocatable bằng nhau trong bản ghi |
| Sức chứa Pod khai báo | 110; đây là giới hạn nút, không phải số Pod đang chạy |
| Pod CIDR | 10.244.0.0/16 |
| Service CIDR | 10.96.0.0/16; đọc tham số API server của lab cặp 2 ngày 06/12/2026 |
| CNI | Cilium 1.18.3; tắt CNI mặc định của kind |
| Cilium | ipam.mode=kubernetes; kubeProxyReplacement=false; operator.replicas=1 |
| Quan sát mạng | Hubble và Hubble Relay bật |
| Namespace ứng dụng | kltn-s4-teastore |
| Chờ cài Cilium / chờ nút | 10 phút / 180 giây |
| Giới hạn vòng đời | Workflow 55 phút; phép đo cặp 30 phút; hẹn dừng EC2 90 phút từ bootstrap |

Cấu hình 1 nút này chưa thay thế cụm 1 control-plane + 3 worker của đề cương. CPU/RAM của nút không phải phần tài nguyên dành riêng cho ứng dụng. MTU và tài nguyên tiêu thụ toàn cụm chưa được tổng hợp trong gói này. Service CIDR và số Pod hệ thống được bổ sung bằng quan sát trực tiếp lab cặp 2, ghi riêng dưới đây.

## 2. Số Pod và số bản sao

Kiểm kê bổ sung trên lab cặp 2 (`47551567089`) lúc 01:10 ngày 06/12/2026 (UTC+7): **12 Pod hệ thống**, gồm 11 trong kube-system và 1 local-path-provisioner trong local-path-storage, tất cả có phase Running. Chi tiết: Cilium 1, Cilium Envoy 1, Cilium Operator 1, CoreDNS 2, etcd 1, Hubble Relay 1, API server 1, controller-manager 1, kube-proxy 1, scheduler 1, local-path-provisioner 1. Đây là số Pod quan sát, không đồng nhất replica của Deployment với DaemonSet hoặc static Pod. Nguồn: `results/teastore-pair-2-system-inventory-20261206-01.json`.

Nếu 10 Pod nền và 7 Pod thăm dò cùng tồn tại với 12 Pod hệ thống này, tổng là **29 Pod**. Đây là tổng suy từ các nhóm thành phần, chưa phải ảnh chụp đồng thời 29 Pod của cặp 2; không dùng làm số Pod cực đại đã đo. Bằng chứng hệ thống bổ sung thuộc cặp 2, không gán ngược cho lượt làm nóng.

**10 Deployment × 1 replica = 10 Pod nền**, gồm 7 Pod TeaStore và 3 Pod đối chứng. `live-inventory.json` xác nhận 10 Pod, 10 Deployment, 7 Service và 7 EndpointSlice trong namespace.

**7 Pod thăm dò** được ghi trong `safetyBudget.probePods` và `sourceMapping` của cửa sổ mutant full-matrix: mô phỏng auth, image, persistence, recommender, webui, witness và outsider. Tổng theo cấu hình khi các Pod cùng tồn tại là **17 Pod trong namespace**, chưa gồm Pod hệ thống. Không lấy ảnh chụp giữa quá trình tạo/xóa Pod làm tổng của cả phép đo; không cộng dồn Pod các cửa sổ.

| Deployment | Replica | Cổng khai báo / vai trò | CPU request / limit | RAM request / limit |
|---|---:|---|---|---|
| npg-outsider | 1 | Không có cổng lắng nghe khai báo | 5m / 100m | 16Mi / 64Mi |
| npg-sentinel | 1 | 8090/8091 theo chương trình đối chứng | 5m / 100m | 16Mi / 64Mi |
| npg-witness | 1 | Không có cổng lắng nghe khai báo | 5m / 100m | 16Mi / 64Mi |
| teastore-auth | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |
| teastore-db | 1 | 3306/TCP | 50m / 1 | 128Mi / 512Mi |
| teastore-image | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |
| teastore-persistence | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |
| teastore-recommender | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |
| teastore-registry | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |
| teastore-webui | 1 | 8080/TCP | 50m / 1 | 256Mi / 768Mi |

Tổng requests của 10 Pod nền: **365m CPU, 1712 MiB RAM**; tổng limits: **7300m CPU, 5312 MiB RAM**. Limits CPU cộng dồn cao hơn 2 vCPU của máy; không bảo đảm mọi Pod được dùng đồng thời đến giới hạn. Chưa cộng Pod thăm dò và hệ thống. Requests/limits không phải số đo tiêu thụ.

## 3. Service và kiểm tra sẵn sàng

| Service | Loại | port → targetPort / giao thức | Selector |
|---|---|---|---|
| teastore-auth | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-auth"}` |
| teastore-db | ClusterIP | 3306 → 3306/TCP | `{"run": "teastore-db"}` |
| teastore-image | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-image"}` |
| teastore-persistence | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-persistence"}` |
| teastore-recommender | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-recommender"}` |
| teastore-registry | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-registry"}` |
| teastore-webui | ClusterIP | 8080 → 8080/TCP | `{"run": "teastore-webui"}` |

TeaStore: readiness TCP tới cổng ứng dụng, chu kỳ 5 giây, timeout 2 giây, ngưỡng thất bại 12, ngưỡng thành công 1 trong inventory. Sentinel: TCP/8090, chu kỳ 2 giây, timeout 1 giây, ngưỡng thất bại 3. Readiness không chứng minh đầy đủ giao dịch nghiệp vụ. Sáu dịch vụ Java dùng heap 64–256 MiB, requests/limits như bảng. Webui dùng ClusterIP, không yêu cầu mở công khai.

## 4. Thông số thăm dò và phạm vi

Pod thăm dò: requests 5m CPU / 16 MiB RAM; limits **1000m CPU / 64 MiB RAM** trong runner thực nghiệm (ghi đè mức CPU 100m của bộ tạo Pod thông thường). Bảy Pod tương ứng requests 35m / 112 MiB, limits 7000m / 448 MiB. Tổng nền + probe: requests **400m CPU / 1824 MiB**, limits **14300m CPU / 5760 MiB**, chưa gồm hệ thống. Đây là phép cộng cấu hình, không phải tiêu thụ hoặc tài nguyên vật lý được bảo đảm.

Bộ tạo Pod riêng đặt runAsNonRoot=true, UID 65532, seccomp RuntimeDefault, allowPrivilegeEscalation=false, readOnlyRootFilesystem=true và bỏ toàn bộ Linux capabilities. Các thuộc tính này đối chiếu mã nguồn `runtime/dedicated.py`; cấu hình tài nguyên thực nghiệm đối chiếu `experiments/runner.py` và manifest. Không suy cấu hình bảo vệ của Pod ứng dụng từ cấu hình probe.

Thông số thực tế từ `effectiveConfig`:
```json
{
  "attempts": 1,
  "timeoutSeconds": 1,
  "retryIntervalSeconds": 0.2,
  "settleSeconds": 0,
  "readinessTimeoutSeconds": 600,
  "readinessPollSeconds": 2
}
```

Giới hạn an toàn từ `safetyBudget` (các upper bound là cận trên, không phải số kết nối đã thực hiện):
```json
{
  "probePods": 7,
  "measurementPairs": 21,
  "measurementAttempts": 21,
  "maxProbePods": 100,
  "maxMeasurementAttempts": 10000,
  "allowedNamespaces": null,
  "scopeEnforced": false,
  "includesControlTraffic": true,
  "controlAttemptsUpperBound": 105,
  "totalAttemptsUpperBound": 126,
  "maxTotalAttempts": 60000,
  "accepted": true
}
```

Cấu hình đối chứng:
```json
{
  "listenerSource": "npg-witness",
  "sentinel": {
    "id": "sentinel",
    "namespace": "kltn-s4-teastore",
    "podSelector": {
      "npg-helper": "npg-sentinel"
    }
  },
  "ports": {
    "TCP": {
      "allow": 8090,
      "deny": 8091
    }
  }
}
```

`allowedNamespaces=null` và `scopeEnforced=false` trong lượt lịch sử này: không mô tả đây là bằng chứng đã áp dụng danh sách namespace cho phép. Probe dùng Pod riêng; không cần curl/nc trong ứng dụng. Cổng ứng dụng kiểm tra là TCP/3306 và TCP/8080; đối chứng TCP/8090 cho phép, TCP/8091 bị chặn. Không coi đây là đánh giá UDP.

## 5. Thiết kế phép đo và phiên bản

- TAM: 21 quan hệ; mỗi đích ứng dụng 1 replica; 21 probe chính và 21 lần thử chính mỗi cửa sổ trong kết quả đã xác minh.
- Một lượt chiến lược: 3 baseline đầu + trước lỗi + mutant + sau khôi phục = 6 cửa sổ. Một cặp: 12 cửa sổ.
- Kế hoạch: 1 cặp làm nóng loại khỏi thống kê, 6 cặp đo; seed 20261130.
- Ca peer-mismatch/M08: đổi peer selector của ingress auth sang nonexistent; dự kiến r010 webui → auth TCP/8080 thiếu quyền; nhãn độc lập còn pending.
- Baseline ingress cho phép nội bộ rộng, không phải chính sách tối thiểu quyền.
- Snapshot Ubuntu: 20261203T000000Z; môi trường Python khóa như dưới.
```json
{
  "python": "3.12.3 (main, Nov 25 2026, 18:13:16) [GCC 13.3.0]",
  "platform": "linux",
  "packages": {
    "PyYAML": "6.0.3",
    "jsonschema": "4.25.1"
  }
}
```

Lịch chạy đã chốt:
```json
[
  {
    "pair": 0,
    "warmup": true,
    "strategies": [
      "full-matrix",
      "change-aware"
    ]
  },
  {
    "pair": 1,
    "warmup": false,
    "strategies": [
      "change-aware",
      "full-matrix"
    ]
  },
  {
    "pair": 2,
    "warmup": false,
    "strategies": [
      "full-matrix",
      "change-aware"
    ]
  },
  {
    "pair": 3,
    "warmup": false,
    "strategies": [
      "change-aware",
      "full-matrix"
    ]
  },
  {
    "pair": 4,
    "warmup": false,
    "strategies": [
      "full-matrix",
      "change-aware"
    ]
  },
  {
    "pair": 5,
    "warmup": false,
    "strategies": [
      "full-matrix",
      "change-aware"
    ]
  },
  {
    "pair": 6,
    "warmup": false,
    "strategies": [
      "change-aware",
      "full-matrix"
    ]
  }
]
```

## 6. Ảnh container và cấu hình chi tiết đã ghi nhận

Danh sách sau lấy từ Deployment thực tế; không sao chép biến môi trường chứa mật khẩu vào báo cáo.

### npg-outsider
```json
{
  "replicas": 1,
  "labels": {
    "npg-helper": "npg-outsider"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": false,
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "npg-outsider",
      "image": "python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e",
      "imagePullPolicy": "IfNotPresent",
      "resources": {
        "limits": {
          "cpu": "100m",
          "memory": "64Mi"
        },
        "requests": {
          "cpu": "5m",
          "memory": "16Mi"
        }
      }
    }
  ]
}
```

### npg-sentinel
```json
{
  "replicas": 1,
  "labels": {
    "npg-helper": "npg-sentinel"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": false,
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "npg-sentinel",
      "image": "python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e",
      "imagePullPolicy": "IfNotPresent",
      "resources": {
        "limits": {
          "cpu": "100m",
          "memory": "64Mi"
        },
        "requests": {
          "cpu": "5m",
          "memory": "16Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 3,
        "periodSeconds": 2,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8090
        },
        "timeoutSeconds": 1
      }
    }
  ]
}
```

### npg-witness
```json
{
  "replicas": 1,
  "labels": {
    "npg-helper": "npg-witness"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": false,
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "npg-witness",
      "image": "python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e",
      "imagePullPolicy": "IfNotPresent",
      "resources": {
        "limits": {
          "cpu": "100m",
          "memory": "64Mi"
        },
        "requests": {
          "cpu": "5m",
          "memory": "16Mi"
        }
      }
    }
  ]
}
```

### teastore-auth
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-auth"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-auth",
      "image": "descartesresearch/teastore-auth:1.4.2@sha256:1babe5ca10bda103daa03f52db3e2357e0d3ec32a9ed549c4b2e2020152b0dac",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-db
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-db"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-db",
      "image": "descartesresearch/teastore-db:1.4.2@sha256:7a22000cc6b5fa7bfa99f7c8ccca68651ddd44684f5a571341723c839722b60c",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 3306,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "512Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "128Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 3306
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-image
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-image"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-image",
      "image": "descartesresearch/teastore-image:1.4.2@sha256:8f339e6b8ee7d7b2c3efd173b1a23c7ffda03ab9d0bc5b8904beb6a1f2e2bd98",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-persistence
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-persistence"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-persistence",
      "image": "descartesresearch/teastore-persistence:1.4.2@sha256:ac6b0fe9aeca04ee31fea20caed0b49af2ddf709c28a2cf1f4b9b041af05279b",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-recommender
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-recommender"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-recommender",
      "image": "descartesresearch/teastore-recommender:1.4.2@sha256:8cd0cc779929f9a03ac5990d09637f95e24bb333cbcc0b8df139c4c16df93d50",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-registry
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-registry"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-registry",
      "image": "descartesresearch/teastore-registry:1.4.2@sha256:25000aa7fb7c1798febd464805d363a402cfe4a26877eb4d50874689efcc3e2f",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

### teastore-webui
```json
{
  "replicas": 1,
  "labels": {
    "app": "teastore",
    "npg-application": "teastore",
    "run": "teastore-webui"
  },
  "serviceAccountName": null,
  "automountServiceAccountToken": "không ghi trong bản thu",
  "hostNetwork": "không ghi trong bản thu",
  "securityContext": {},
  "containers": [
    {
      "name": "teastore-webui",
      "image": "descartesresearch/teastore-webui:1.4.2@sha256:d0e490bd025167fefaf84d43f978c3c6d14fad9bf3cba9bc49ef902a0d106078",
      "imagePullPolicy": "IfNotPresent",
      "ports": [
        {
          "containerPort": 8080,
          "protocol": "TCP"
        }
      ],
      "resources": {
        "limits": {
          "cpu": "1",
          "memory": "768Mi"
        },
        "requests": {
          "cpu": "50m",
          "memory": "256Mi"
        }
      },
      "readinessProbe": {
        "failureThreshold": 12,
        "periodSeconds": 5,
        "successThreshold": 1,
        "tcpSocket": {
          "port": 8080
        },
        "timeoutSeconds": 2
      }
    }
  ]
}
```

## 7. Bằng chứng và giới hạn đo

Thư mục nguồn: `results/teastore-locked-warmup-47402106454/lab/evidence/`.

- `bootstrap/nodes.json`: topology, capacity, runtime, kernel.
- `bootstrap/helm-releases.json`, `docker-version.txt`, `os-packages.txt`, `ubuntu-snapshot.txt`: phiên bản thực tế; danh sách gói đầy đủ nằm ở tệp gốc.
- `runtime/teastore-pair/manifest.json`: hash định nghĩa, bundle, mã nguồn và lịch.
- `runtime/teastore-pair/pair-00/full-matrix/live-inventory.json`: tài nguyên ứng dụng thực tế.
- `runtime/teastore-pair/pair-00/full-matrix/raw/peer-mismatch/mutant/evidence.json`: cấu hình hiệu lực, nhận diện nguồn, thời gian chờ và đối chứng.

Kết quả và CPU/RSS tiến trình điều phối: [báo cáo làm nóng](sprint-6/ket-qua-lam-nong-moi-truong-khoa.md). Chưa có số đo peak RAM, CPU toàn cụm, băng thông, IOPS, mức tranh chấp host, chi phí thực tế theo lượt hoặc tổng Pod hệ thống. Không gán giá trị 0 cho các mục chưa đo. Thông số máy chủ và bootstrap đối chiếu `infra/aws/ci-config.json`, `infra/aws/bootstrap-lab.sh`, `scripts/aws_ci_lab.py`; cấu hình không tự thay bằng chứng thực thi.
