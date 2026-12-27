# Đối chiếu trích dẫn trong báo cáo 27/12

NT505-NetPolGuard-27-12-Tong-hop.docx và bản PDF cùng tên. Số trang tính từ trang bìa của PDF. Loại danh mục hình và ba trang tài liệu tham khảo khi đếm. Số lần xuất hiện gồm bảng và chú thích hình. Một số trích dẫn xuất hiện nhiều lần trên cùng trang.

Bảng kiểm tra vị trí sử dụng. Việc xuất hiện trong văn bản chưa chứng minh nguồn hỗ trợ mọi nhận định trên trang.

| Số | Tài liệu | Trang PDF | Lượt |
|---|---|---|---:|
| [1] | Inside Job: Defending Kubernetes Clusters Against Network Misconfigurations | 12, 25, 29, 31 | 4 |
| [2] | NPV: Fast Network Policy Verification for Cloud-Native Networking | 12, 29, 31 | 3 |
| [3] | KUBETEUS: An Intelligent Network Policy Generation Framework for Containers | 29, 31 | 2 |
| [4] | Configuration Defects in Kubernetes | 27 | 1 |
| [5] | An Empirical Study and Benchmark of Kubernetes Misconfiguration Scanners | 61, 62 | 2 |
| [6] | Intent-Driven Network Isolation for the Cloud Computing Continuum | 30, 31 | 2 |
| [7] | Analyzing and mitigating (with LLMs) the security misconfigurations of Helm charts from Artifact Hub | 30, 31 | 2 |
| [8] | Network Policies | 12, 21, 22, 43, 47, 77 | 8 |
| [9] | Service | 20, 21 | 2 |
| [10] | Policy Enforcement Modes. | 23 | 1 |
| [11] | Analyzing Microservice Connectivity with Kubesonde | 12, 25, 29, 31 | 5 |
| [12] | Automatic Test Packet Generation | 30, 31 | 2 |
| [13] | Kubernetes Components. | 18 | 1 |
| [14] | Pods. | 19, 21 | 3 |
| [15] | Labels and Selectors. | 19, 20, 21 | 3 |
| [16] | Pod Lifecycle. | 25 | 1 |
| [17] | Introduction to Cilium & Hubble. | 23 | 1 |
| [18] | Understanding GitHub Actions. | 27, 28 | 2 |
| [19] | Regression testing minimization, selection and prioritization: a survey | 23, 30, 31 | 3 |
| [20] | The Oracle Problem in Software Testing: A Survey | 24, 26 | 2 |
| [21] | TeaStore | 50 | 2 |
| [22] | Online Boutique | 51 | 2 |
| [23] | Train Ticket | 59, 67, 69 | 3 |
| [24] | Network Policy Analyzer | 47, 66, 67, 68, 69 | 6 |
| [25] | Design and implementation of a framework for validating kubernetes policies through automatic test generation | 12, 31 | 3 |
| [26] | Kano: Efficient Container Network Policy Verification | 29, 31 | 3 |
| [27] | Verikube: Automatic and Efficient Verification for Container Network Policies | 29, 31 | 2 |

## Căn cứ theo nguồn

- [Bảng đối chiếu 11 công trình](chapter2-sources.md) ghi trang và nội dung dùng để so sánh phương pháp.
- [4] Zhang và cộng sự, IEEE TSE, 2026, [DOI 10.1109/TSE.2026.3659785](https://doi.org/10.1109/TSE.2026.3659785). Bản tác giả, tóm tắt và tr. 12, mục 5.1.2.3, dòng 21–25. Tác giả phân biệt khuyến nghị của Checkov về Pod thiếu NetworkPolicy với lỗi quan sát trong dữ liệu. Không gán nguồn gốc ca M22 cho tập lỗi của bài này.
- [5] Eom và Hwang, Zenodo, 2026, [DOI 10.5281/zenodo.21288745](https://doi.org/10.5281/zenodo.21288745). [Vị trí hai mẫu và cách chuyển bộ chọn](../../docs/experiments/rq1-selector-transfer.md). Đây là dữ liệu đối chiếu sau thiết kế, không phải nguồn của toàn bộ 18 ca.
- [20] Barr và cộng sự, IEEE TSE 41(5), 2015, tr. 507–525, [DOI 10.1109/TSE.2014.2372785](https://doi.org/10.1109/TSE.2014.2372785). [Bản toàn văn](https://web.eecs.umich.edu/~weimerw/2019-481F/readings/testoracles.pdf), mục 1, 4, 5 và 7. Phân biệt việc thực thi phép thử với việc xác định kết quả đúng. TAM là cách nhóm cụ thể hóa chuẩn đối chiếu trong phạm vi chính sách mạng.
- [8]–[10], [13]–[18] và [21]–[24] là tài liệu kỹ thuật hoặc kho phần mềm. Bảng ghi vị trí dẫn trong báo cáo, chưa xác minh lại toàn bộ phiên bản trực tuyến của các nguồn này.

SHA-256 của PDF đã kiểm tra là `9406ccb52d88e36c3449d893fb292bd0996ed962e3a7ab116c6b79be286474b7`.
