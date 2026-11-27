"""
Test script for /api/upload-stl endpoint with ASCII and Binary STL files.
"""
import io
import trimesh
from fastapi.testclient import TestClient
from backend.main import app

def generate_sample_binary_stl():
    """Generates a binary STL mesh."""
    box = trimesh.creation.box(extents=(75.0, 45.0, 8.0))
    stl_bytes = box.export(file_type="stl")
    return stl_bytes

def generate_sample_ascii_stl():
    """Generates a simple ASCII STL string."""
    ascii_stl = """solid simple_triangle
  facet normal 0 0 1
    outer loop
      vertex 0 0 0
      vertex 60 0 0
      vertex 30 50 0
    endloop
  endfacet
endsolid simple_triangle
"""
    return ascii_stl.encode("utf-8")

def test_upload_stl():
    client = TestClient(app)

    # 1. Test binary STL
    print("[1] Testing binary STL upload...")
    binary_bytes = generate_sample_binary_stl()
    files = {"file": ("bracket_3d.stl", io.BytesIO(binary_bytes), "application/sla")}
    res = client.post("/api/upload-stl", files=files)
    print(f"Status Code: {res.status_code}")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    print("Response JSON:", data)
    assert data["success"] is True
    assert data["filename"] == "bracket_3d.stl"
    assert "part" in data
    part = data["part"]
    assert part["name"] == "bracket_3d"
    assert part["shape_type"] == "polygon"
    assert part["width"] == 75.0
    assert part["height"] == 45.0
    assert part["thickness"] == 8.0
    assert len(part["vertices"]) >= 3
    print("[+] Binary STL upload PASSED!")

    # 2. Test ASCII STL
    print("\n[2] Testing ASCII STL upload...")
    ascii_bytes = generate_sample_ascii_stl()
    files = {"file": ("triangle_test.stl", io.BytesIO(ascii_bytes), "text/plain")}
    res = client.post("/api/upload-stl", files=files)
    print(f"Status Code: {res.status_code}")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    print("Response JSON:", data)
    assert data["success"] is True
    assert data["filename"] == "triangle_test.stl"
    assert "part" in data
    part = data["part"]
    assert part["name"] == "triangle_test"
    assert part["width"] > 0
    assert part["height"] > 0
    print("[+] ASCII STL upload PASSED!")

    # 3. Test invalid extension
    print("\n[3] Testing invalid extension (non-STL)...")
    files = {"file": ("invalid.txt", io.BytesIO(b"hello world"), "text/plain")}
    res = client.post("/api/upload-stl", files=files)
    print(f"Status Code: {res.status_code}")
    assert res.status_code == 400
    print("[+] Invalid file handling PASSED!")

    print("\n=======================================================")
    print("ALL /api/upload-stl ENDPOINT TESTS PASSED SUCCESSFULLY!")
    print("=======================================================")

if __name__ == "__main__":
    test_upload_stl()
