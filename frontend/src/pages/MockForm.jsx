import { useState } from "react";

function MockForm() {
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

    function submit(event) {
        event.preventDefault();

        console.log("Form submitted: ", formData)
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
                        type = "number"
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
        </div>
    );
}

export default MockForm;