import { useState } from "react";

function MockForm() {
    const [downloadUrl, setDownloadUrl] = useState("");
    
    const [formData, setFormData] = useState({
        name: "George Xiao",
        email: "nunya@business.com",
        number: "1234",
        organizationName: "501c(3)",
    });
    
    function change(event) {
        const {name, value} = event.target;

        setFormData((prev) => ({
            ...prev,
            [name]: value,
        }));
    }

    async function submit(event) {
        event.preventDefault();

        const response = await fetch("http://localhost:8000/api/mock-form", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formData),
        })
        console.log("Form submitted: ", formData)
        const jsonData = JSON.stringify(formData, null, 2);
        console.log(jsonData);

        const backendResponse = await response.json();
        console.log("Backend Response: ", backendResponse);
        setDownloadUrl(backendResponse.downloadUrl);
    }

    return (
        <div style={{ textAlign: "left"}}>
            <h1>Mock Form</h1>

            <form 
                onSubmit={submit}
                style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "flex-start",
                    gap: "15px"
                }}
            >
                <label>
                    Name:
                    <input
                        type = "text"
                        name = "name"
                        value = {formData.name}
                        onChange={change}   
                    />
                </label>
                <label>
                    Email:
                    <input
                        type = "text"
                        name = "email"
                        value = {formData.email}
                        onChange={change}   
                    />
                </label>
                <label>
                    Number:
                    <input
                        type = "text"
                        name = "number"
                        value = {formData.number}
                        onChange={change}   
                    />
                </label>
                <label>
                    Organization Name:
                    <input
                        type = "text"
                        name = "organizationName"
                        value = {formData.organizationName}
                        onChange={change}   
                    />
                </label>
                <button type="submit">Submit</button>
            </form>
            {downloadUrl && (
                <div>
                    <p>Document generated successfully!</p>

                    <a href={downloadUrl} target="_blank">
                        Download Document
                    </a>
                </div>
            )}
        </div>
    );
}

export default MockForm;