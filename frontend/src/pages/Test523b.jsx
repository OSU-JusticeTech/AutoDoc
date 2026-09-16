import { useState } from "react";

function Test523B() {
    const [downloadUrl, setDownloadUrl] = useState("");
    const [error, setError] = useState("");

    const [formData, setFormData] = useState(
        Object.fromEntries(
            Array.from({ length: 38 }, (_, index) => [
                `field${index + 1}`,
                String(index + 1),
            ])
        )
    );

    function change(event) {
        const { name, value } = event.target;

        setFormData((prev) => ({
            ...prev,
            [name]: value,
        }));
    }

    async function submit(event) {
        event.preventDefault();

        setError("");
        setDownloadUrl("");

        console.log("Sending 523B fields:");
        console.log(formData);

        try {
            const response = await fetch(
                "http://localhost:8000/api/test-523b",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify(formData),
                }
            );

            const backendResponse = await response.json();

            console.log("523B response:");
            console.log(backendResponse);

            if (!response.ok) {
                throw new Error(
                    `Backend returned ${response.status}`
                );
            }

            if (!backendResponse.downloadUrl) {
                throw new Error(
                    JSON.stringify(backendResponse)
                );
            }

            setDownloadUrl(backendResponse.downloadUrl);

        } catch (err) {
            console.error(err);
            setError(err.message);
        }
    }

    return (
        <div>
            <h1>Form 532B Field Test</h1>

            <form onSubmit={submit}>
                {Object.entries(formData).map(
                    ([fieldName, value]) => (
                        <div key={fieldName}>
                            <label>
                                {fieldName}:
                                <input
                                    type="text"
                                    name={fieldName}
                                    value={value}
                                    onChange={change}
                                />
                            </label>
                        </div>
                    )
                )}

                <button type="submit">
                    Generate 532B
                </button>
            </form>

            {error && (
                <p>Error: {error}</p>
            )}

            {downloadUrl && (
                <div>
                    <p>Document generated successfully!</p>

                    <a
                        href={downloadUrl}
                        target="_blank"
                        rel="noreferrer"
                    >
                        Download Form 532B
                    </a>
                </div>
            )}
        </div>
    );
}

export default Test523B;